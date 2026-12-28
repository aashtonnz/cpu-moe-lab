"""Offline ideal-feedback experiment. No oracle labels in the live prototype."""
from rule109 import *
from reference109 import expected
from functools import lru_cache
import numpy as np
import sys

ROOT=Path(__file__).resolve().parent
BUDGETS=[0,1,2,4,8,16]
ARMS=['uniform','small','large']

@lru_cache(None)
def expressions(mask):
    if mask.bit_count()==1:
        bit=VAR[ABC[mask.bit_length()-1]]
        return {bit,ALL^bit}
    out=set()
    for left in range(1,mask):
        right=mask^left
        if (left&mask)!=left or left>right:
            continue
        for x in expressions(left):
            for y in expressions(right):
                out.add(x&y)
                out.add(x|y)
    return out

def family():
    return {0,ALL}.union(*(expressions(j) for j in range(1,32)))

def learn(base,proposal,held,feedback):
    tables=np.array(sorted(base if proposal is None else base|{proposal}),dtype='uint32')
    weights=np.ones(len(tables),dtype='int64')
    if proposal is not None:
        dist=np.bitwise_count(tables ^ np.uint32(proposal)).astype('int64')
        weights<<=(32-dist)
    assert len(tables)*2**33<2**63
    votes=((tables[:,None]>>np.arange(32,dtype='uint32'))&1).astype('int64')
    eligible=np.array([w not in held for w in WORLDS])
    asks=[]
    snapshots=[]
    stopped=False
    for budget in BUDGETS:
        while True:
            total=int(weights.sum())
            counts=weights@votes
            if stopped or len(asks)==budget:
                break
            minority=np.where(eligible,np.minimum(counts,total-counts),0)
            best=int(minority.argmax())
            if not minority[best]:
                stopped=True
                break
            x=WORLDS[best]
            y=feedback(x)
            assert y in ('Y','N')
            asks.append([x,y])
            eligible[best]=False
            keep=votes[:,best]==int(y=='Y')
            votes,weights=votes[keep],weights[keep]
        table=sum(1<<j for j,n in enumerate(counts) if 2*int(n)>total) if total else None
        snapshots.append(dict(budget=budget,n=len(asks),remaining=len(weights),table=table))
    return asks,snapshots

def analyze(root):
    for h,f in (line.split() for line in (ROOT/'adapt.sha256').read_text().splitlines()):
        assert digest((ROOT.parents[1]/f).read_bytes())==h
    base=family()
    documents=json.loads((ROOT/'policies.json').read_text())
    outputs={m:json.loads((root/m/'results.json').read_text()) for m in ARMS[1:]}
    traces=[]
    for i,item in enumerate(documents):
        held={x for x in item['cases'] if '?' not in x}
        assert len(held)==5
        for v in [0,1]:
            def answer(x):
                return expected(i,v,x)
            seeds={'uniform':None}
            for m,out in outputs.items():
                rec=out['versions'][2*i+v]
                assert (rec['i'],rec['v'])==(i,v)
                seeds[m]=parse(rec['rule']) if rec['valid'] else None
            learned={m:learn(base,t,held,answer) for m,t in seeds.items()}
            # Score only after finishing every active query for this policy.
            truth=sum(1<<k for k,x in enumerate(WORLDS) if answer(x)=='Y')
            gold=''.join(map(answer,item['cases']))
            for m,(questions,steps) in learned.items():
                for step in steps:
                    code=''.join(verdict(step['table'],x)[0] for x in item['cases'])
                    step.update(pred=code,correct=sum(x==y for x,y in zip(code,gold)),exact=step['table']==truth)
                traces.append(dict(i=i,v=v,m=m,proposal=seeds[m],truth=truth,gold=gold,representable=truth in base or truth==seeds[m],questions=questions,steps=steps))
    summary={}
    for m in ARMS:
        runs=[x for x in traces if x['m']==m]
        summary[m]=dict(covered=sum(t['representable'] for t in runs),points=[])
        for j,b in enumerate(BUDGETS):
            steps=[x['steps'][j] for x in runs]
            pairs=[(u==y,z==y) for x in runs for u,z,y in zip(x['steps'][0]['pred'],x['steps'][j]['pred'],x['gold'])]
            summary[m]['points'].append(dict(budget=b,asked=sum(s['n'] for s in steps),correct=sum(s['correct'] for s in steps),
                fixed=pairs.count((False,True)),lost=pairs.count((True,False)),exact=sum(s['exact'] for s in steps),
                empty=sum(not s['remaining'] for s in steps)))
    a,b=[out['rows'] for out in outputs.values()]
    agree=[u for u,z in zip(a,b,strict=True) if u['reuse']==z['reuse']!='INVALID']
    return dict(size=len(base),summary=summary,agree=len(agree),shared_errors=sum(r['reuse']!=r['gold'] for r in agree),
                traces=traces)

if __name__=='__main__':
    print(json.dumps(analyze(Path(sys.argv[1])),separators=(',',':')))
