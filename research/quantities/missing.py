"""Post hoc. Did the learned head even recover the negative examples used for fitting?"""
import sys
import json
import hashlib
import collections
from pathlib import Path
from cases import cases,nums
from trainset import extract

MARKERS=['an unspecified number','an unknown amount','[redacted]','?']


def inputs(t):
    for r in extract(t):
        if r['kind']=='missing':
            yield 'fit',r['uid'],r['q'],r['doc']
    for s in cases():
        r=s['turns'][1]
        (a,b,x),=[z for z in nums(r['doc']) if z[2]==r['values'][1]]
        for key in MARKERS:
            yield key,s['section'],r['q'],r['doc'][:a]+key+r['doc'][b:]


def generate(rows,d,base):
    from reader import Features,Head,sha,reply
    from safetensors.torch import load_file
    reader=Features(base)
    head=Head().eval()
    assert sha(d/'head.safetensors')==json.loads((d/'fit.json').read_text())['head']
    head.load_state_dict(load_file(str(d/'head.safetensors')))
    with (d/'missing.jsonl').open('x') as f:
        for key,uid,q,p in rows:
            r=reply(reader,head,q,p)
            print(json.dumps([key,uid,r['action'],r['answer'],r['prob'][1]]),file=f,flush=True)


def report(rows,d):
    path=d/'missing.jsonl'
    trace=list(map(json.loads,path.read_text().splitlines()))
    assert len(trace)==360
    groups={}
    for (k,uid,q,p),(key,rid,act,ans,prob) in zip(rows,trace,strict=True):
        assert (k,uid)==(key,rid) and 0<=prob<=1
        assert act!='missing' or ans=='UNKNOWN'
        for group in ([k] if k=='fit' else [k,'new']):
            groups.setdefault(group,collections.Counter()).update(n=1,explicit=act=='missing',unknown=ans=='UNKNOWN')
    return dict(trace=hashlib.sha256(path.read_bytes()).hexdigest(),groups=groups)


if __name__=='__main__':
    t,d,*extra=map(Path,sys.argv[1:])
    rows=list(inputs(t))
    if extra:
        generate(rows,d,*extra)
    print(json.dumps(report(rows,d),indent=2))
