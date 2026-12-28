"""Broad comparison with a frozen sample rule that never requires a target program."""
import json
import sys
import hashlib
from pathlib import Path
from collections import Counter
from cases import ROOT,HASH,normal,cases
from trainset import extract,nums,matches


def hashstr(s):
    return hashlib.sha256(s.encode()).hexdigest()


def sample(train,val):
    import duckdb
    assert hashlib.sha256(val.read_bytes()).hexdigest()==HASH
    fit=extract(train)
    seen={r['section'] for r in fit}
    excluded=cases()+json.loads((ROOT.parent/'evidence/cases.json').read_text())
    assert seen.isdisjoint(r['section'] for r in excluded)
    seen.update(r['section'] for r in excluded)
    docs={' '.join(r['doc'].casefold().split()) for r in fit}
    for r in excluded:
        for t in r['turns']:
            assert ' '.join(t['doc'].casefold().split()) not in docs
    rows=[]
    db=duckdb.connect(config={'threads':1})
    for s,uid,p,q,ans in db.read_parquet(str(val)).fetchall():
        if s in seen or len(set(ans['spans']))!=1 or len(p.split())>180 or not 3<=len(nums(p))<=16:
            continue
        if ' '.join(p.casefold().split()) not in docs:
            rows.append((s,uid,p,q,ans['spans'][0]))
    return sorted(rows,key=lambda r:hashstr(r[1]))[:320]


def category(p,g):
    ns=nums(p)
    if g.casefold() in p.casefold() or (g.isdigit() and int(g) in [x[2] for x in ns]):
        return 'literal'
    if g.isdigit() and matches(ns,int(g)):
        return 'possible'
    return 'other'


def generate(rows,base,d):
    from reader import Features,Head,reply,sha
    from safetensors.torch import load_file
    reader=Features(base)
    head=Head().eval()
    assert sha(d/'head.safetensors')==json.loads((d/'fit.json').read_text())['head']
    head.load_state_dict(load_file(str(d/'head.safetensors')))
    with (d/'transfer.jsonl').open('x') as f:
        for s,uid,p,q,g in rows:
            r=reply(reader,head,q,p)
            del r['prob']
            r['span']=reader.read(q,[p])[0]['answer']
            print(json.dumps(dict(uid=uid,section=s,gold=g,group=category(p,g),**r),ensure_ascii=False),
                  file=f,flush=True)


def report(rows,d):
    trace=list(map(json.loads,(d/'transfer.jsonl').read_text().splitlines()))
    assert len(rows)==len(trace)==320==len(set(r['uid'] for r in trace))
    groups={}
    for (s,uid,p,q,g),r in zip(rows,trace,strict=True):
        assert (s,uid,g,category(p,g))==(r['section'],r['uid'],r['gold'],r['group'])
        assert r['copy']==r['span']
        if r['action'] in ['gap','sum']:
            a,b=r['sources']
            assert all(tuple(x) in nums(p) for x in (a,b)) and a[0]<b[0]
            assert r['answer']==str(abs(a[2]-b[2]) if r['action']=='gap' else a[2]+b[2])
        else:
            assert r['answer']==(r['copy'] if r['action']=='copy' else 'UNKNOWN')
        x,y=[normal(r[k])==normal(g) for k in ['span','answer']]
        for key in ['all',r['group'],r['action']]:
            c=groups.setdefault(key,Counter())
            c.update(dict(n=1,span=x,learned=y,gain=y and not x,loss=x and not y))
    return dict(sections=len({r['section'] for r in trace}),groups=groups,
                trace=hashlib.sha256((d/'transfer.jsonl').read_bytes()).hexdigest())


if __name__=='__main__':
    t,v,d,*extra=map(Path,sys.argv[1:])
    rows=sample(t,v)
    if extra:
        generate(rows,extra[0],d)
    print(json.dumps(report(rows,d),indent=2))
