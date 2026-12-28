"""Post-hoc tests. Keep all original review labels intact."""
import json
import sys
from pathlib import Path


def analyse(data):
    n=len(data['inputs'])
    rows={(r['m'],r['i']):r for r in data['rows']}
    out={}
    for relax in (False,True):
        scores={}
        for m in data['groups']:
            def passes(r):
                return r['passed'] or (relax and r['code']=='P' and
                    r.get('stop')!='cap' and r['note']=='Preserves the facts but repeats the same sentence form three times.')
            scores[m]={i for i in range(n) if passes(rows[m,i])}
        a=scores['learned']
        out['allow_repetition' if relax else 'original']={
            m:dict(total=len(b),authored=len(b&set(range(24))),public=len(b-set(range(24))),
                   learned_only=sorted(a-b),other_only=sorted(b-a)) for m,b in scores.items()}
    out['source_order_changed']=[]
    out['wording']={}
    for i in range(n):
        r=rows['learned',i]
        steps=r['details']
        if [s[0] for s in steps]!=list(range(len(steps))):
            out['source_order_changed'].append(i)
        k=sum(s[1]=='learned' for s in steps)
        name='all' if k==len(steps) else 'some' if k else 'none'
        g=out['wording'].setdefault(name,dict(n=0,passed=0,faithful=0))
        g['n']+=1
        g['passed']+=r['passed']
        g['faithful']+=r['faithful']
    return out


if __name__=='__main__':
    print(json.dumps(analyse(json.loads(Path(sys.argv[1]).read_text())),indent=2))
