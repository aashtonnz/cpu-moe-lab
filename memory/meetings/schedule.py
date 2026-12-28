"""Read a transcript and query one fictional, single-time-zone calendar."""
import argparse
import json
from pathlib import Path
import re

from samples import BOOK, DROP, FUNCTION, CLOCK
from reader import Reader, top, OP_MIN, ROLE_MIN, OPS, TAGS, Clarify

DAY=('today','tomorrow')
TIME=r'(?:[01][0-9]|2[0-3]):[0-5][0-9]'
WORD=r'[A-Za-z]+'
TOKEN=re.compile(rf'{TIME}|{WORD}|[^\s]')
RESERVED=set('it them this that they these those his her him us one other same another both all any everything something nothing mine me whoever either latter former everyone there here none next last first previous later earlier'.split()) | FUNCTION
REJECT=set('no not never unless after before around about by or except without only until if pending provided assuming subject approval approved maybe possibly roughly whenever once later earlier instead-of maybe today-only each every repeat daily depending confirmed busy occupied hour-long must might should would tentative tentatively'.split())
CANCEL=set(DROP+['cancelled','canceled','off'])
SAFE=FUNCTION | set('my our your calendar diary meet meets entry event slot time meeting appointments calls session starts begins for from to with on open free available am are will have schedule scheduled booked scheduled booking half starting at move moved start begin now please thank thanks could can tell show check day going put pencil in gets up new going ahead leave give remove cancel updated change pushed bring forward'.split())


def require(condition,message):
    if not condition:
        raise Clarify(message)


def minutes(s):
    require(re.fullmatch(TIME,s),'Use HH:MM')
    value=int(s[:2])*60+int(s[3:])
    require(value<=1410,'Slot crosses midnight')
    return value


def decide(events,query):
    active={}
    trace=[]
    for i,event in enumerate(events,1):
        op,name,*details=event
        require(re.fullmatch('[a-z]+',name),'Invalid name')
        if name in active:
            trace[active[name][0]-1]='cancelled' if op=='cancel' else 'rescheduled'
        if op=='cancel':
            require(not details and name in active,'Cancellation has no active meeting')
            del active[name]
            trace.append('cancellation')
        else:
            require(op=='set' and len(details)==2 and details[0] in DAY,'Invalid start')
            day,t=details
            active[name]=(i,day,t,minutes(t))
            trace.append('active')
    kind,a,b=query
    if kind=='when':
        require(b in DAY and re.fullmatch('[a-z]+',a),'Invalid meeting question')
        hit=active.get(a)
        ids=[hit[0]] if hit and hit[1]==b else []
        answer=hit[2] if ids else 'UNKNOWN'
    else:
        require(kind=='free' and a in DAY,'Invalid availability question')
        start=minutes(b)
        ids=sorted(i for i,d,t,m in active.values() if d==a and start<m+30 and m<start+30)
        answer='BUSY' if ids else 'FREE'
    for i in ids:
        trace[i-1]='blocks' if kind=='free' else 'selected'
    return dict(answer=answer,support=ids,trace=trace)


def tokenize(text):
    words=[m for m in TOKEN.finditer(text) if m[0]!=',']
    require(0<len(words)<=28 and all(re.fullmatch(f'{WORD}|{TIME}',m[0]) for m in words),
            'Unsupported word, punctuation or time')
    require(not re.search(r'[A-Za-z0-9]:[0-9]{2}[A-Za-z0-9]|[A-Za-z0-9][0-9]{2}:',text),
            'Missing word boundary')
    return words


def language(low,op,record,roles):
    seen=set(low)
    require(not seen & REJECT,'Unsupported condition or wording')
    require(all(w in SAFE for w,r in zip(low,roles) if r=='other'),'Unaccounted word')
    require(all(w not in RESERVED for w,r in zip(low,roles) if r=='label'),'Unclear meeting name')
    require([w for w in low if w in DAY]==[w for w,r in zip(low,roles) if r=='day'],
            'Day was ignored')
    require([w for w in low if re.fullmatch(TIME,w)]==[w for w,r in zip(low,roles) if r=='destination'],
            'Clock was ignored')
    require(not seen & {'and','also','plus','then'},'Use one instruction at a time')
    require(bool(seen&CANCEL)==(op=='withdraw'),'Unresolved cancellation')
    if 'hour' in seen or 'half' in seen:
        require('half an hour' in ' '.join(low) or 'half hour' in ' '.join(low),'Unsupported duration')
    if op=='query':
        if record[0]=='free':
            require(seen&{'free','available','open','book','schedule','fit','time'},'Unclear availability')
        else:
            require(seen&{'when','time','start','begins'},'Unclear start query')


def neural(net,text,is_query,strict):
    matches=tokenize(text)
    low=[m[0].lower() for m in matches]
    words=[CLOCK if re.fullmatch(TIME,m[0]) else m[0] for m in matches]
    logits,op_scores=net.logits(words)
    oi,p=top(op_scores)
    tags,probs=top(logits)
    op=OPS[int(oi)]
    roles=[TAGS[int(k)] for k in tags]
    require(p>=OP_MIN and probs.min()>=ROLE_MIN,'Low confidence')
    require(op in (('query',) if is_query else ('assign','withdraw')),'Unrecognized operation')
    names=[w for w,r in zip(low,roles) if r=='label']
    days=[w for w,r in zip(low,roles) if r=='day']
    clocks=[w for w,r in zip(low,roles) if r=='destination']
    require('excluded' not in roles and all(w in DAY for w in days),'Invalid fields')
    shape=len(names),len(days),len(clocks)
    if op=='assign' and shape==(1,1,1):
        record=['set',names[0],days[0],clocks[0]]
    elif op=='withdraw' and shape==(1,0,0):
        record=['cancel',names[0]]
    elif op=='query' and shape==(1,1,0):
        record=['when',names[0],days[0]]
    elif op=='query' and shape==(0,1,1):
        record=['free',days[0],clocks[0]]
    else:
        raise Clarify('Missing or extra field')
    if strict:
        language(low,op,record,roles)
    spans=[dict(word=m[0],start=m.start(),end=m.end(),role=r,score=round(float(s),5))
           for m,r,s in zip(matches,roles,probs)]
    return dict(text=text,record=record,operation=op,score=round(float(p),5),spans=spans)


def grammar(text,is_query):
    s=' '.join(m[0].lower() for m in tokenize(text))
    s=re.sub(r'^(?:please |could you |can you )','',s)
    name=r'(?:(?:the|my|our) )?(?P<name>[a-z]+)(?: meeting| call| session)?'
    day=r'(?P<day>today|tomorrow)'
    t=rf'(?P<time>{TIME})'
    patterns=[]
    if is_query:
        patterns.append(('when',rf'(?:when is|when does|what time is|what time does|at what time is) {name}(?: start| begin| scheduled)? {day}'))
        for slot in [rf'{day} at {t}',rf'at {t} {day}']:
            patterns.append(('free',rf'(?:am i|is my calendar) (?:free|available|open) {slot}'))
        for slot in [rf'{day} (?:at )?{t}',rf'{t} {day}']:
            patterns.append(('free',rf'is {slot} (?:free|available|open)'))
    else:
        patterns.append(('cancel',rf'(?:{"|".join(DROP)}|call off) {name}'))
        patterns.append(('cancel',rf'{name} is (?:cancelled|canceled|off)'))
        for slot in [rf'{day} (?:at )?{t}',rf'{t} {day}']:
            patterns.append(('set',rf'(?:{"|".join(BOOK)}) {name}(?: for| to| at)? {slot}'))
            patterns.append(('set',rf'{name}(?: starts| begins| is| is scheduled| is booked)?(?: for| at)? {slot}'))
    for kind,pattern in patterns:
        m=re.fullmatch(pattern,s)
        if m:
            fields=m.groupdict()
            require(fields.get('name') not in RESERVED|REJECT,'Unclear name')
            return dict(text=text,record=[kind]+[fields[k] for k in ('name','day','time') if k in fields])
    raise Clarify('Outside grammar')


def predict(rules,question,net=None,strict=True):
    try:
        require(0<len(rules)<=4096 and 0<len(question)<=512,'Length')
        clauses=rules.strip().removesuffix('.').split('.')
        require(len(clauses)<=32,'Too many instructions')
        inputs=[s.strip() for s in clauses]+[question.strip().removesuffix('?')]
        parsed=[]
        for i,text in enumerate(inputs):
            q=i==len(clauses)
            parsed.append(grammar(text,q) if net is None else neural(net,text,q,strict))
        events=[p['record'] for p in parsed[:-1]]
        query=parsed[-1]['record']
        return dict(events=events,query=query,parsed=parsed,**decide(events,query))
    except Clarify as e:
        return dict(answer='CLARIFY',reason=str(e))


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('rules')
    ap.add_argument('question')
    a=ap.parse_args()
    print(json.dumps(predict(a.rules,a.question,Reader(a.model)),indent=2))
