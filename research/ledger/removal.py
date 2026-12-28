"""Recompute all masked inputs from source IDs. No model weights required."""
from cases104 import *
from index104 import Memory,compile_query,search
from collections import Counter

RULES=['index','forced','vote']


def choose(plan,m):
    if plan['unresolved']:
        return None
    pair=[]
    for k,x in enumerate(plan['labels']):
        y=plan['labels'][1-k]
        candidates=m.index.get(x,set())-m.index.get(y,set())
        if not candidates:
            return None
        scores={i:len(set(plan['shared'])&set(m.rows[i]['terms'])) for i in candidates}
        best=[i for i,v in scores.items() if v==max(scores.values())]
        if len(best)!=1:
            return None
        pair.extend(best)
    return pair


def guess(doc,q,method):
    m=Memory()
    m.refresh(doc)
    plan=compile_query(q,m.index)
    assert plan['op'] in OPS
    pair=choose(plan,m) if method=='vote' else search(plan,m,method=='forced')[1]
    if not pair:
        return [],'UNKNOWN'
    values=[m.rows[i]['value'] for i in pair]
    return values,str(execute(*values)[OPS.index(plan['op'])])


def masks(t):
    ns=nums(t['doc'])
    (i,j,k),=matches(ns,int(t['gold']))
    h=int(hashlib.sha256(t['uid'].encode()).hexdigest(),16)
    other=[p for p in range(len(ns)) if p not in (i,j)]
    def mask(n):
        a,b,x=ns[n]
        return t['doc'][:a]+'[blank]'+t['doc'][b:]
    return [t['doc'],mask(other[(h//2)%len(other)]),mask([i,j][h%2])]


def results(items):
    info={}
    for method in RULES:
        public=Counter()
        authored=Counter()
        rows=[]
        for i,item in enumerate(items):
            if i<8:
                ok=[]
                for j,t in enumerate(item['turns'][:5]):
                    args,y=guess(t['doc'],t['q'],method)
                    ok.append(y==t['gold'] and sorted(args)==sorted(t['values']))
                    if j==4:
                        authored['missing']+=ok[-1]
                    else:
                        authored['grounded']+=ok[-1]
                        authored['declined']+=not args
                authored['complete']+=all(ok)
            else:
                t=item['turns'][0]
                state=[]
                replies=[]
                for step,p in zip(('original','irrelevant','needed'),masks(t)):
                    args,y=guess(p,t['q'],method)
                    ok=not args if step=='needed' else y==t['gold'] and sorted(args)==sorted(t['values'])
                    public[step]+=ok
                    state.append(ok)
                    replies.append([args,y])
                public['complete']+=all(state)
                rows.append(dict(i=i,replies=replies,passes=state))
        info[method]=dict(public=public,authored=authored,rows=rows)
    return info


if __name__=='__main__':
    print(json.dumps(results(cases()),separators=(',',':')))
