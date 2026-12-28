"""Rebuild each user-visible stream from timestamps and original token bytes."""
import bisect
import csv
import hashlib
import json
import re
import statistics as stats
import sys
from tokenizers import Tokenizer
from launch98 import BASE,MODELS,ROOT,ARMS,Path,jobs,tasks,sha,prepare,chat

REF='aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4'


def byte_alphabet():
    # Invert the standard byte-level BPE alphabet for exact UTF-8 boundaries.
    keep=list(range(33,127))+list(range(161,173))+list(range(174,256))
    other=[i for i in range(256) if i not in keep]
    return {chr(k):v for k,v in zip(keep+list(range(256,256+len(other))),keep+other)}


ALPHABET=byte_alphabet()


def content(run):
    return bytes.fromhex(run['hex']).decode('utf-8',errors='replace')


def key(i,text):
    return hashlib.sha256(f'98/{i}/{text.strip()}'.encode()).hexdigest()[:10]


def check(turn,m,body,cap,begin):
    assert turn['digest']==hashlib.sha256(chat(m,body)).hexdigest()
    assert turn['stop'] in ('cap','eog') and 0<turn['prompt']<=2048-cap
    assert len(turn['events'])<=cap and (turn['stop']=='cap')==(len(turn['events'])==cap)
    size=0
    for token,n,t in turn['events']:
        assert token>=0 and size<=n and begin<=t<=turn['end_ns']
        begin,size=t,n
    assert size==len(bytes.fromhex(turn['hex']))


def records(d):
    path=d/'trace.jsonl'
    meta=json.loads((d/'meta.json').read_text())
    assert sha(path)==meta['trace'] and meta['base']==BASE and sha(ROOT/'lock.sha256')==meta['lock']
    assert meta['models']=={k:list(v) for k,v in MODELS.items()}
    cases=tasks()
    for s,(i,m) in zip(path.read_text().splitlines(),jobs(),strict=True):
        row=json.loads(s)
        assert (row['i'],row['method'])==(i,m)
        case=cases[i]
        planner=row['plan']
        assert (planner is not None)==m.endswith('+live')
        if planner:
            check(planner,'q',prepare(case,case['source'],True),96,0)
            note=content(planner).strip()
        else:
            note=case['given' if m.endswith('+given') else 'source']
        check(row['response'],m[0],prepare(case,note),384,planner['end_ns'] if planner else 0)
        yield row


def anonymous(rows,field):
    show=set()
    for r in rows:
        if r[field] is None:
            continue
        text=content(r[field]).strip()
        show.add((r['i'],key(r['i'],text),text))
    for i,k,s in sorted(show):
        print(i,k,repr(s))


def ends(text,tok):
    parts=[]
    for piece in tok.encode(text,add_special_tokens=False).tokens:
        parts.append(bytes(ALPHABET[c] for c in piece))
    assert b''.join(parts)==text.encode()
    n=0
    for part in parts:
        n+=len(part)
        yield n


def stream(row,tok):
    text=content(row)
    data=bytes.fromhex(row['hex'])
    assert data==text.encode()
    events=row['events']
    finish=row['end_ns']
    stops=[n for _,n,t in events]
    when=[t for _,n,t in events]
    first_byte=len(text[:len(text)-len(text.lstrip())+1].encode()) if text.strip() else None
    times=[when[bisect.bisect_left(stops,e)] for e in ends(text,tok)]
    # Leading whitespace is included in the first visible burst.
    first=when[bisect.bisect_left(stops,first_byte)] if first_byte else finish
    bins={}
    for t in times:
        t=max(t,first)
        bins[t]=bins.get(t,0)+1
    points=sorted(set([first,*bins,finish]))
    gap=max((b-a for a,b in zip(points,points[1:])),default=0)
    peak=max(bins.values(),default=0)
    later=len(times)-bins.get(first,0)
    elapsed=finish-first
    rate=1e9*later/elapsed if elapsed else 0.
    words=re.findall(r"[^\W_]+",text.casefold())
    grams=[tuple(words[j:j+4]) for j in range(len(words)-3)]
    return dict(first_ms=first/1e6,end_ms=finish/1e6,native=len(events),visible=len(times),
                first_count=bins.get(first,0),later=later,raw=rate,whole=len(times)*1e9/finish,
                largest=peak,gap_ms=gap/1e6,smooth=gap<=250000000 and peak<=8 and later>0,
                words=len(text.split()),repeats=len(grams)-len(set(grams)),stop=row['stop'])


def reviews(name):
    out={}
    with (ROOT/name).open() as f:
        for k,verdict,note in csv.reader(f,delimiter='\t'):
            assert k not in out and verdict in ('ok','facts','prose','both') and note
            out[k]=(verdict,note)
    return out


def score(r,ref,grades,plans):
    response=r['response']
    text=content(response)
    k=key(r['i'],text)
    v,explanation=grades[k]
    result=stream(response,ref)
    length=100<=result['words']<=160 and result['visible']>=128
    full=length and v=='ok' and result['stop']=='eog'
    worthy=full and result['smooth']
    p=r['plan']
    plan=None
    if p:
        note=content(p).strip()
        code=key(r['i'],note)
        verdict,reason=plans[code]
        plan=dict(key=code,text=note,valid=verdict=='ok',reason=reason,ms=p['end_ns']/1e6,
                  native=len(p['events']),stop=p['stop'])
    return dict(i=r['i'],method=r['method'],key=k,text=text.strip(),plan=plan,grade=v,reason=explanation,
                length=length,full=full,credit=result['raw'] if worthy else 0.,**result)


def summary(sub):
    assert sorted(x['i'] for x in sub)==list(range(6))
    passed={x['i'] for x in sub if x['full']}
    sec=sum(x['end_ms'] for x in sub)/1000
    writing=sum(x['end_ms']-x['first_ms'] for x in sub)/1000
    med=lambda name:round(stats.median(x[name] for x in sub),2)
    return dict(accepted=len(passed),pairs=sum({i,i+1}<=passed for i in (0,2,4)),
                facts=sum(x['grade'] in ('ok','prose') for x in sub),
                usable=sum(x['grade']=='ok' for x in sub),length=sum(x['length'] for x in sub),
                capped=sum(x['stop']=='cap' for x in sub),repeat=med('repeats'),
                smooth=sum(x['smooth'] for x in sub),raw100=sum(x['raw']>=100 for x in sub),
                joint=sum(x['credit']>=100 and x['first_ms']<=2000 for x in sub),
                seconds=round(sec,3),plan_seconds=round(sum(x['plan']['ms'] for x in sub if x['plan'])/1000,3),
                plan_valid=sum(bool(x['plan'] and x['plan']['valid']) for x in sub),
                median_first=med('first_ms'),p95_first=round(max(x['first_ms'] for x in sub),2),
                overall=round(sum(x['visible'] for x in sub)/sec,2),
                pooled=round(sum(x['later'] for x in sub)/writing,2) if writing else 0,
                median_raw=med('raw'),p10_raw=round(min(x['raw'] for x in sub),2),
                p10_credit=round(min(x['credit'] for x in sub),2),
                accepted_per_minute=round(60*len(passed)/sec,2))


def measure(d,path):
    assert sha(path)==REF
    ref=Tokenizer.from_file(str(path))
    grades=reviews('review.tsv')
    plans=reviews('plans.tsv')
    rows=[score(r,ref,grades,plans) for r in records(d)]
    assert set(grades)=={r['key'] for r in rows}
    assert set(plans)=={r['plan']['key'] for r in rows if r['plan']}
    groups={m:summary([r for r in rows if r['method']==m]) for m in ARMS}
    return dict(groups=groups,rows=rows)


if __name__=='__main__':
    d=Path(sys.argv[1])
    if len(sys.argv)==2 or sys.argv[2]=='plans':
        anonymous(records(d),'response' if len(sys.argv)==2 else 'plan')
    else:
        print(json.dumps(measure(d,Path(sys.argv[2])),ensure_ascii=False,separators=(',',':')))
