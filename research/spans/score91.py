"""Grade from masked decisions and count useful output, copied words and delivery bursts."""
from bisect import bisect_left
import csv
import json
import math
from pathlib import Path
import re
from statistics import median
import sys
from tokenizers import Tokenizer
from cases91 import cases
from inspect91 import read,CODE
from launch import METHODS,HERE,sha

TOKENIZER='aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4'
GROUPS=('relay','combine','explain')


def byte_decoder():
    # Qwen's byte-level alphabet represents non-printable bytes above U+00FF.
    visible=set(range(33,127))|set(range(161,173))|set(range(174,256))
    missing=[x for x in range(256) if x not in visible]
    return {**{chr(x):x for x in visible},**{chr(256+i):x for i,x in enumerate(missing)}}


DECODER=byte_decoder()


def bytes_per_token(tok,text):
    enc=tok.encode(text,add_special_tokens=False)
    pieces=[bytes(DECODER[x] for x in s) for s in enc.tokens]
    assert b''.join(pieces)==text.encode()
    return pieces


def delivery(r,tok):
    # Assign a reference token to the instant its last byte became visible.
    pieces=bytes_per_token(tok,r['text'])
    ends=[b for _,b,_ in r['events']]+[len(r['text'].encode())]
    times=[t for _,_,t in r['events']]+[r['ms']]
    clocks=[]
    end=0
    for p in pieces:
        end+=len(p)
        clocks.append(times[bisect_left(ends,end)])
    first=None
    for i,b in enumerate(ends):
        if r['text'].encode()[:b].decode(errors='ignore').strip():
            first=times[i]
            break
    chunks={}
    for t in clocks:
        t=max(t,first or t)
        chunks[t]=chunks.get(t,0)+1
    stamps=list(chunks)+[r['ms']]
    gap=max((b-a for a,b in zip(stamps,stamps[1:])),default=0)
    largest=max(chunks.values(),default=0)
    smooth=len(chunks)>1 and first is not None and largest<=8 and gap<=250 and r['ms']>first
    rate=1000*(len(pieces)-next(iter(chunks.values())))/(r['ms']-first) if smooth else 0
    return dict(visible=len(pieces),first=first,gap=gap,largest=largest,smooth=smooth,rate=rate)


def words(s):
    return re.findall(r"\w+(?:[’']\w+)?",s.casefold())


def overlap(text,notes):
    # Union over every contiguous five-word match, in either method.
    w=words(text)
    grams=set()
    for s in notes:
        u=words(s)
        grams.update(tuple(u[i:i+5]) for i in range(len(u)-4))
    shared=set()
    for i in range(len(w)-4):
        if tuple(w[i:i+5]) in grams:
            shared.update(range(i,i+5))
    whole=sum(text.count(s) for s in notes)
    return dict(words=len(w),overlap=len(shared),whole=whole)


def decisions(path):
    with path.open() as f:
        data=list(csv.DictReader(f,delimiter='\t'))
    assert len({x['key'] for x in data})==len(data)
    assert all(x['pass'] in ('0','1') and x['reason'].strip() for x in data)
    return {x['key']:(x['pass']=='1',x['reason']) for x in data}


def grade(folder,token_file,review=HERE/'decisions.tsv'):
    assert sha(token_file)==TOKENIZER
    tok=Tokenizer.from_file(str(token_file))
    scores=decisions(review)
    records=read(folder)
    assert set(scores)=={v['key'] for v in records.values()}
    rows=cases()
    for i,r in enumerate(rows):
        r['results']={}
        for method in METHODS:
            v=records[i,method]
            ok,reason=scores[v['key']]
            tags=[chr(m[1][0]) for m in CODE.finditer(v['raw'].encode())] if method=='plan' else []
            stats=overlap(v['text'],r['notes'])
            accepted=ok and v['valid'] and '@' not in v['text'] and not (r['kind']=='explain' and stats['whole'])
            measured=delivery(v,tok)
            r['results'][method]=dict(text=v['text'],raw=v['raw'],key=v['key'],stop=v['stop'],accepted=accepted,
                reason=reason,ms=v['ms'],prompt=v['n'],native=len(v['ids']),first_model=v['events'][0][2] if v['events'] else None,
                peak=v['peak'],tags=tags,expanded=sum(len(words(r['notes'][ord(t)-65])) for t in tags),
                **measured,**stats)
    return rows


def aggregate(rows,method):
    vals=[r['results'][method] for r in rows]
    seconds=sum(x['ms'] for x in vals)/1000
    count=sum(x['accepted'] for x in vals)
    complete=sum(a['accepted'] and b['accepted'] for a,b in zip(vals[::2],vals[1::2],strict=True))
    assert all(a['name']==b['name'] for a,b in zip(rows[::2],rows[1::2],strict=True))
    stats={k:sum(v[k] for v in vals) for k in ('prompt','native','visible','words','expanded','overlap','whole')}
    visible_ok=sum(v['visible'] for v in vals if v['accepted'])
    first=[v['first'] for v in vals if v['first'] is not None]
    good_rate=[v['rate'] if v['accepted'] else 0 for v in vals]
    return dict(n=len(vals),accepted=count,pairs=complete,seconds=round(seconds,6),accepted_min=round(count*60/seconds,3),
        median_first_ms=round(median(first),3) if first else None,
        first_total_s=round(sum(first)/1000,5),model_first_s=round(sum(v['first_model'] or v['ms'] for v in vals)/1000,5),
        accepted_visible=visible_ok,accepted_visible_per_s=round(visible_ok/seconds,3),
        max_burst=max(v['largest'] for v in vals),burst_failures=sum(v['largest']>8 for v in vals),
        gap_failures=sum(v['gap']>250 for v in vals),tagged=sum(bool(v['tags']) for v in vals),
        references=sum(len(v['tags']) for v in vals),
        repeated_codes=sum(len(v['tags'])-len(set(v['tags'])) for v in vals),
        repeat_replies=sum(len(v['tags'])>len(set(v['tags'])) for v in vals),
        accepted_with_codes=sum(bool(v['tags']) and v['accepted'] for v in vals),
        incomplete=sum(v['stop']!='eog' for v in vals),
        full_sentence_replies=sum(v['whole']>0 for v in vals),
        max_eligible_rate=round(max(good_rate),3),p10_rate=round(sorted(good_rate)[math.ceil(len(vals)*.1)-1],3),
        peak_kib=max(v['peak'] for v in vals),**stats)


def summary(rows):
    groups={}
    for g in ('all',*GROUPS):
        sub=[r for r in rows if g=='all' or r['kind']==g]
        base,plan=[aggregate(sub,m) for m in METHODS]
        diffs=[int(r['results']['plan']['accepted'])-int(r['results']['direct']['accepted']) for r in sub]
        speed=plan['seconds']<=.8*base['seconds']
        yield_up=plan['accepted_min']>base['accepted_min']
        paired=plan['pairs']>=base['pairs']
        groups[g]=dict(direct=base,plan=plan,saved_pct=round(100*(1-plan['seconds']/base['seconds']),2),
            gained=diffs.count(1),lost=diffs.count(-1),faster=sum(r['results']['plan']['ms']<r['results']['direct']['ms'] for r in sub),
            speed=speed,yield_up=yield_up,paired=paired,
            narrow=speed and yield_up and paired and plan['accepted']>=base['accepted'])
    checks=dict(speed=groups['all']['speed'],yield_up=groups['all']['yield_up'],
        pairs=all(groups[g]['paired'] for g in GROUPS),explain=groups['explain']['plan']['pairs']>=3)
    return dict(groups=groups,checks=checks,proceed=all(checks.values()))


if __name__=='__main__':
    print(json.dumps(summary(grade(*map(Path,sys.argv[1:]))),indent=2))
