"""An oracle is allowed one decision per literal token or matching span."""
from audit105 import *


def path(target,sources,cap=None,reuse=False):
    n=len(target)
    cost=[0]*(n+1)
    choice=[None]*n
    for i in range(n-1,-1,-1):
        best=1+cost[i+1]
        action=[1,-1,-1]
        for j,src in enumerate(sources+([target[:i]] if reuse else [])):
            for start,v in enumerate(src):
                if v!=target[i]:
                    continue
                end=min(n-i,len(src)-start,cap or n)
                for k in range(1,end+1):
                    if src[start+k-1]!=target[i+k-1]:
                        break
                    alt=1+cost[i+k]
                    if alt<best:
                        best=alt
                        action=[k,j,start]
        cost[i],choice[i]=best,action
    i=0
    program=[]
    while i<n:
        k,j,start=choice[i]
        program.append(choice[i])
        if j>=0:
            src=sources[j] if j<len(sources) else target[:i]
            assert src[start:start+k]==target[i:i+k]
        i+=k
    assert len(program)==cost[0]
    return program


def project(d,p):
    assert sha(p)==REF
    tok=Tokenizer.from_file(str(p))
    cs=requests()
    def encode(s):
        return tok.encode(s,add_special_tokens=False).ids
    out=[]
    for r in sorted(records(d),key=lambda r:r['i']):
        if r['m']!='q_direct':
            continue
        c=cs[r['i']]
        target=encode(bytes.fromhex(r['hex']).decode())
        sources=list(map(encode,[' '.join(c['draft']),c['update'],c['brief']]))
        first=r['native'][0][2]/1e9
        avg=(r['end_ns']/1e9-first)/(len(r['native'])-1)
        paths={}
        for name,cap,reuse in [('any',None,False),('eight',8,False),('history',None,True)]:
            ops=path(target,sources,cap,reuse)
            count=len(ops)
            paths[name]=dict(decisions=count,required_dps=count*100/len(target),
                             projected_rate=len(target)/(first+avg*(count-1)),
                             projected_without_start=len(target)/(avg*count),
                             literals=sum(j<0 for k,j,x in ops),program=ops)
        out.append(dict(i=r['i'],n=len(target),first=first,avg=avg,**paths))
    return out


if __name__=='__main__':
    print(json.dumps(project(*map(Path,sys.argv[1:])),separators=(',',':')))
