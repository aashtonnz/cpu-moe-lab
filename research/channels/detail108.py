"""Exploratory sensitivity to format and to the shared prompt step."""
from audit108 import *
def leading(rows,qs):
    results={}
    for m in ARMS:
        seen=[]
        for r in sorted((v for v in rows if v['m']==m and not v['write']),key=lambda v:v['i']):
            f=re.match(r'^\s*(YES|NO)\b',r['text'],re.I)
            seen.append(None if f is None else f[1].upper())
        correct=[y==key for y,key in zip(seen,[k for t in qs if not t['write'] for k in t['keys']],strict=True)]
        results[m]=dict(first=seen,explicit=sum(y is not None for y in seen),right=sum(correct),
                        both=sum(x and y for x,y in zip(correct[::2],correct[1::2])))
    return results

def details():
    res=json.loads((ROOT/'results.json').read_text())
    obs=json.loads((ROOT/'energy.json').read_text())['25']['observations']
    filtered=[r for r in obs if r['step']>=2]
    ids=sorted(set(r['i'] for r in filtered))
    means={k:statistics.mean(statistics.mean(r[k] for r in filtered if r['i']==i) for i in ids)
           for k in ('fixed','prompt','previous','current','aligned')}
    return dict(leading=leading(res['rows'],items()),later=dict(requests=len(ids),positions=len(filtered),means=means))

if __name__=='__main__':
    print(json.dumps(details(),indent=2))
