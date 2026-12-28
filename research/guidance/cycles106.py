"""Exploratory timing from one visible Qwen token through the next Qwen token.
Omit the last block, whose generated tokens never need to be read back.
"""
from score106 import *
def cycles(d,ref):
    rows,tok,k=records(d,ref)
    results=[]
    for row in sorted(rows,key=lambda r:(r['m'],r['i'])):
        m=row['m']
        if m=='direct':
            continue
        step=interval(m,k)
        ids=[y for y,n,t in row['events']]
        # A complete cycle starts when the chosen token arrives. It ends
        # at the next anchor. A stop marker is not a visible token.
        t=[ns for y,n,ns in row['events']]
        ns=[t[j]-t[j-step] for j in range(step,len(ids),step)]
        total=sum(ns)
        n=step*len(ns)
        result=dict(i=row['i'],m=m,ns=ns,n=n,s=total/1e9,rate=n*1e9/total if total else None,
                    reference_matches=tok.encode(row['text'],add_special_tokens=False).ids==ids)
        results.append(result)
    out={}
    for m in sorted(set(r['m'] for r in results)):
        subset=[r for r in results if r['m']==m and r['n']]
        v=[r['rate'] for r in subset]
        out[m]=dict(cycles=sum(len(r['ns']) for r in subset),median=statistics.median(v),
                    pooled=sum(r['n'] for r in subset)/sum(r['s'] for r in subset),
                    minimum=min(v),over=sum(x>=100 for x in v),n=len(v),
                    reference_matches=all(r['reference_matches'] for r in subset))
    return dict(groups=out,rows=results)


if __name__=='__main__':
    print(json.dumps(cycles(*map(Path,sys.argv[1:])),separators=(',',':')))
