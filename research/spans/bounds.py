"""Optimistic hindsight diagnostic. No ideal choices are fed to a writer."""
from pathlib import Path
import json
import sys
from tokenizers import Tokenizer
from score91 import GROUPS,TOKENIZER,grade,sha,bytes_per_token


def matches(target,sources):
    # Each dictionary entry stores the longest exact contiguous match at this position.
    best=[0]*len(target)
    for source in sources:
        lengths=[0]*(len(source)+1)
        for i in range(len(target)-1,-1,-1):
            for j,s in enumerate(source):
                lengths[j]=lengths[j+1]+1 if target[i]==s else 0
            best[i]=max(best[i],max(lengths))
    return best


def minimum(best,limit=None,price=1):
    # Pay 1 to write a literal, or price for a span anywhere in a single note.
    cost=[0]*(len(best)+1)
    for i in range(len(best)-1,-1,-1):
        end=min(best[i],limit if limit is not None else best[i])
        cost[i]=min([1+cost[i+1]]+[price+cost[i+k] for k in range(2,end+1)])
    return cost[0]


def bound(r,tok):
    d=r['results']['direct']
    text=bytes_per_token(tok,d['text'])
    sources=[bytes_per_token(tok,lead+s) for s in r['notes'] for lead in ('',' ')]
    best=matches(text,sources)
    return dict(visible=len(text),optimistic=minimum(best),eight=minimum(best,8),
                two_choices=minimum(best,price=2),costly_eight=minimum(best,8,2))


def diagnose(rows,token_file):
    assert sha(token_file)==TOKENIZER
    tok=Tokenizer.from_file(str(token_file))
    data=[bound(r,tok) for r in rows]
    results={}
    for g in ('all',*GROUPS):
        sub=[(r,x) for r,x in zip(rows,data) if g=='all' or r['kind']==g]
        out={}
        for pool in ('all','accepted'):
            subset=[x for r,x in sub if pool=='all' or r['results']['direct']['accepted']]
            out[pool]=dict(n=len(subset),**{k:sum(v[k] for v in subset) for k in data[0]})
        results[g]=out
    return results


if __name__=='__main__':
    folder,token_file=map(Path,sys.argv[1:])
    print(json.dumps(diagnose(grade(folder,token_file),token_file),indent=2))
