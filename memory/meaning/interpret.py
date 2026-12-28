"""Use the same candidate fields for every new reader, then run the old calendar."""
from argparse import ArgumentParser
import json
from pathlib import Path
import re

from classify import Classifier
from phrases import PLACEHOLDERS
from schedule import DAY, TIME, Clarify, require, decide, SAFE
from clock_score import direct

TOKEN=re.compile(rf"{TIME}|[A-Za-z]+(?:'[A-Za-z]+)?|[^\s]")
# Capitalization is part of the task contract. Suppress sentence-initial function words.
START=SAFE | set("""please book pencil block remove add put mark arrange take shift change drop bring reschedule
postpone rebook cancel delete move transfer include set note record enter reserve plan fix give
get tell show find remind check confirm hold leave make let keep fit clear strike erase push
write schedule switch grab pick work how does is would am i when where what which could can will
should at on from by for in to are do my we our a the this kindly just actually now also then
later there after before perhaps may if maybe next only never don't without provided supposing
avoid instead unless currently tentatively assuming any lock free start allow pencilled prefer
create need have has due save unset revise think imagine it being was as and forget skip
tomorrow today""".split())
WARN=set("""unless except not never no if whether maybe perhaps possibly potentially tentatively tentative
might may probably roughly around about approximately circa before after until between prior
later earlier earliest latest pending subject provided assuming contingent depending conditional
approval considering consider likely without optional either or alternatively usually normally
sometime sometimes unconfirmed proposal provisional provisionally weekly daily every recurring
fortnightly repeats repeating eventually prefer hoped hope wish somewhere anytime whenever
estimated estimate hopefully possible only nearly almost shortly near unsure uncertain chance
apparently supposed expected undecided once""".split())
TIME_LIMIT=set('hour hours minute minutes half longer shorter lasting duration lasts'.split())
HOLD=set('keep retain leave preserve restore reinstate confirm check move shift postpone book'.split())
REVERSE=set('busy unavailable taken occupied conflict conflicts booked blocked overlaps clash clashes full'.split())
KINDS={'fields','warnings','familiar','words','context','guarded_words','guarded_context','agreement'}
THRESHOLD=.80


def parse(text,query):
    tokens=[t for t in TOKEN.finditer(text.replace('’',"'")) if t[0]!=',']
    require(0<len(tokens)<=40,'Length or empty clause')
    low=[m[0].lower() for m in tokens]
    require(all(re.fullmatch(rf"{TIME}|[a-z]+(?:'[a-z]+)?",w) for w in low),'Unsupported punctuation or number')
    require(not re.search(r'[A-Za-z0-9][0-9]{2}:|:[0-9]{2}[A-Za-z0-9]',text),'Clock boundaries')
    names=[]; days=[]; times=[]; spans=[]; normalized=[]
    for i,(m,w) in enumerate(zip(tokens,low)):
        if w in DAY:
            role='D'
            days.append(w)
        elif re.fullmatch(TIME,w):
            role='T'
            times.append(w)
        elif (m[0][0].isupper() and w!='i' and (i>0 or w not in START)
              and re.fullmatch('[a-z]+',w)):
            role='N'
            names.append(w)
        else:
            role='word'
        spans.append(dict(text=text[m.start():m.end()],start=m.start(),end=m.end(),role=role))
        normalized.append(PLACEHOLDERS.get(role,w))
    shape=len(names),len(days),len(times)
    if query and shape==(1,1,0):
        record=['when',names[0],days[0]]
    elif query and shape==(0,1,1):
        record=['free',days[0],times[0]]
    elif not query and shape==(1,1,1):
        record=['set',names[0],days[0],times[0]]
    elif not query and shape==(1,0,0):
        record=['cancel',names[0]]
    else:
        raise Clarify('Unresolved name, day or time')
    return dict(record=record,text=text,spans=spans,normalized=' '.join(normalized))


def warning(c):
    op=c['record'][0]
    words=[s['text'].lower().replace('’',"'") for s in c['spans'] if s['role']=='word']
    seen=set(words)
    if seen&WARN or any(w.endswith("n't") for w in seen):
        return 'Condition, uncertainty or negation'
    phrase=' '+' '.join(words)+' '
    if seen&TIME_LIMIT and not any(' '+s+' ' in phrase for s in ('half an hour','half hour')):
        return 'Explicit duration'
    if op=='free' and (seen&REVERSE or seen&{'end','finish','ending'}):
        return 'Possible reversal of availability'
    if op=='cancel' and seen&HOLD:
        return 'Unclear cancellation'
    if op in ('when','set') and seen&{'finish','end','finishes','ends','ending','concludes','over','wrap','cancel','cancelled','canceled'}:
        return 'Unclear start time'
    if op=='set' and ('by' in seen or ' from now ' in phrase):
        return 'Unclear time limit'
    return None


def check(c,model,kind):
    op=c['record'][0]
    text=c['normalized']
    if kind in ('warnings','familiar','guarded_words','guarded_context','agreement'):
        reason=warning(c)
        if reason:
            return reason
    if kind=='familiar' and not set(text.split())<=model.allowed[op]:
        return 'Unfamiliar wording'
    for head in ('words','context'):
        if kind in (head,'guarded_'+head,'agreement'):
            p=model.score(op,text,head=='context')
            c[head]=round(p,6)
            if p<THRESHOLD:
                return head+' below threshold'
    return None


def predict(rules,question,model,kind):
    if kind=='previous':
        return direct(rules,question)
    if kind not in KINDS:
        raise ValueError(kind)
    parsed=[]
    try:
        require(0<len(rules)<=4096 and 0<len(question)<=512,'Text too long')
        clauses=rules.strip().removesuffix('.').split('.')
        require(len(clauses)<=32,'Too many instructions')
        for i,text in enumerate(clauses+[question.strip().removesuffix('?').removesuffix('.')]):
            c=parse(text.strip(),i==len(clauses))
            parsed.append(c)
            reason=check(c,model,kind)
            if reason:
                raise Clarify(reason)
        events=[p['record'] for p in parsed[:-1]]
        query=parsed[-1]['record']
        return dict(events=events,query=query,parsed=parsed,**decide(events,query))
    except Clarify as exc:
        return dict(answer='CLARIFY',reason=str(exc),parsed=parsed)


if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('rules')
    p.add_argument('question')
    p.add_argument('--mode',choices=sorted(KINDS),default='guarded_context')
    args=p.parse_args()
    print(json.dumps(predict(args.rules,args.question,Classifier(args.folder),args.mode),indent=2))
