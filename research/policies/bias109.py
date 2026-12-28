"""Post-hoc label bias check. Train offsets only on the five other domains."""
from score109 import *
import collections,large109
from itertools import product

def best(scores,u,v):
    x,y,z=scores
    if x>=y+u and x>=z+v:
        return 'Y'
    return 'N' if y+u>=z+v else 'U'

def report(folder,large=False):
    if large:
        large109.select()
    meta,events,_=read(folder)
    rows=[r for (*_,m),r in events.items() if m=='direct']
    counts=lambda a:dict(sorted(collections.Counter(a).items()))
    for r in rows:
        r['gold']=expected(r['i'],r['v'],r['case'])
        assert best(r['call']['scores'],0,0)==r['answer']
    out=[]
    for i in range(6):
        train=[(r['call']['scores'],r['gold']) for r in rows if r['i']!=i]
        test=[r for r in rows if r['i']==i]
        assert len(train)==80 and len(test)==16
        def loss(pair):
            u,v=pair
            return (sum(best(s,u,v)!=y for s,y in train),u*u+v*v,u,v)
        u,v=min(product([j/2 for j in range(-24,25)],repeat=2),key=loss)
        for r in test:
            r['pred']=best(r['call']['scores'],u,v)
        out.append(dict(i=i,N=u,U=v,
            base=sum(r['answer']==r['gold'] for r in test),
            adjusted=sum(r['pred']==r['gold'] for r in test)))
    return dict(gold=counts(r['gold'] for r in rows),choices=counts(r['answer'] for r in rows),
                restricted_changed=sum(r['call']['tokens'][0]!=r['call']['best'] for r in rows),
                adjusted_choices=counts(r['pred'] for r in rows),folds=out,
                adjusted=sum(r['pred']==r['gold'] for r in rows),
                load_s=meta['load_ns']/1e9,warm_s=meta['warm']['ns']/1e9,
                peak_gib=max(r['call']['rss'] for r in events.values() if r['call'])/1048576)

if __name__=='__main__':
    root=Path(sys.argv[1])
    print(json.dumps({m:report(root/m,m=='large') for m in ['small','large']},indent=2))
