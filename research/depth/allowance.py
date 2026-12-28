"""Exploratory hindsight sensitivity for the frozen model's recorded next tokens."""
from pathlib import Path
import json
import sys
from statistics import median
from measure import load,DEPTH


def budget(first,errors):
    # Every decision costs at least one block. Use the errors on the
    # positions where giving up accuracy buys the most blocks back.
    assert 0<=errors<=len(first)
    return errors+sum(sorted(first)[:len(first)-errors])


def sensitivity(full,cut,details):
    steps=[x for r in full.values() for x in r if x['j']]
    first=[s['first'] for s in steps]
    ms=sum(s['ms'] for s in steps)
    n=len(first)
    after=sum(r['full_count']-1 for r in details)
    head=median(v['ms'] for x in steps for v in x['p'])
    results=[]
    for pct in (100,99,95,90,75,50):
        errors=n*(100-pct)//100
        depth=budget(first,errors)/n
        ms0=ms*depth/DEPTH
        ms1=(ms-n*head)*depth/DEPTH+n*head
        results.append(dict(agreement=pct,errors=errors,mean_min_depth=round(depth,4),
                            uniform_tps=round(1000*after/ms0,4),reserved_tps=round(1000*after/ms1,4)))
    return results


if __name__=='__main__':
    print(json.dumps(sensitivity(*load(*map(Path,sys.argv[1:]))),indent=2))
