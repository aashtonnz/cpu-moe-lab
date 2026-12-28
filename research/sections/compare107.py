"""Exploratory paired replay. Supply identical preceding tokens for either schedule."""
from audit107 import *
REPLAY=Path('build-stage2/out/compare107')


def inputs(d,ref):
    tok,pairs=records(d,ref)
    out=[]
    for i,q in enumerate(requests()):
        s,b=[next(r for r,t in pairs if r['i']==i and r['m']==m) for m in ('serial','batch')]
        def choices(r):
            z=[[] for j in range(4)]
            for t,line in r['rounds']:
                for a,y,p in parse('round '+line):
                    z[a].append(y)
            return z
        out.append((s['common'],prompts(q,'serial'),choices(s),choices(b)))
    return out


def trials(n):
    order=list(range(n))
    random.Random(10721).shuffle(order)
    return [(order[0],1),(order[0],0)]+[(i,v) for j,i in enumerate(order) for v in (j%2,1-j%2)]


def run(d,ref,model,dest):
    assert sha(model)==SMALL
    dataset=inputs(d,ref)
    runs=[]
    dest.mkdir(exist_ok=True,parents=True)
    with (dest/'replay.log').open('xb') as log,subprocess.Popen([REPLAY,model],stdin=-1,stdout=-1,stderr=log) as p:
        for i,serial in trials(len(dataset)):
            common,prompts_,src,alt=dataset[i]
            p.stdin.write(f'{i} {serial} {common}\n'.encode())
            for text,x,y in zip(prompts_,src,alt):
                p.stdin.write(f'{len(text)}\n'.encode()+text)
                p.stdin.write((str(len(x))+' '+' '.join(f'{t} {y[j] if j<len(y) else -2}' for j,t in enumerate(x))+'\n').encode())
            p.stdin.flush()
            q,z,elapsed,calls,n=map(int,p.stdout.readline().split())
            assert (q,z)==(i,serial)
            picked=[[] for _ in src]
            margins={}
            for _ in range(n):
                a,j,t,g,has=p.stdout.readline().split()
                a,j,t=int(a),int(j),int(t)
                assert j==len(picked[a])
                picked[a].append(t)
                if int(has) and str(a) not in margins:
                    margins[str(a)]=[j,float(g)]
            runs.append(dict(i=i,serial=serial,ns=elapsed,calls=calls,choices=picked,margins=margins))
            print(len(runs),flush=True)
        p.stdin.close()
        assert p.wait()==0
    info=dict(binary=sha(REPLAY),model=SMALL,trace=sha(d/'live.jsonl'),runs=runs)
    (dest/'replay.json').write_text(json.dumps(info,separators=(',',':'))+'\n')


def summarize(d,ref,raw):
    verify('replay')
    data=inputs(d,ref)
    info=json.loads(raw.read_text())
    assert info['trace']==sha(d/'live.jsonl') and info['model']==SMALL
    rows=info['runs']
    assert [(r['i'],r['serial']) for r in rows]==trials(len(data))
    for r in rows:
        _,_,s,b=data[r['i']]
        sizes=list(map(len,s))
        assert sizes==list(map(len,r['choices'])) and r['ns']>0
        assert r['calls']==1+(sum(sizes) if r['serial'] else max(sizes))
    findings=[]
    for i,(_,_,s,b) in enumerate(data):
        a,z=[next(r for r in rows[2:] if r['i']==i and r['serial']==serial) for serial in (1,0)]
        def misses(y):
            return sum(x!=t for u,v in zip(s,y) for x,t in zip(u,v,strict=True))
        changes=[]
        for lane,(x,y) in enumerate(zip(s,b)):
            first=next((j for j,(u,v) in enumerate(zip(x,y)) if u!=v),None)
            if first is None:
                assert x==y
                continue
            j,ga=a['margins'][str(lane)]
            l,gz=z['margins'][str(lane)]
            assert j==l==first and math.isfinite(ga) and math.isfinite(gz)
            changes.append(dict(lane=lane,j=j,serial_margin=ga,batch_margin=gz,
                reproduced=a['choices'][lane][:j+1]==x[:j+1] and z['choices'][lane][:j+1]==y[:j+1]))
        findings.append(dict(i=i,serial_s=a['ns']/1e9,batch_s=z['ns']/1e9,positions=sum(map(len,s)),changes=changes,
                             serial_different=misses(a['choices']),batch_different=misses(z['choices'])))
    return findings


if __name__=='__main__':
    args=list(map(Path,sys.argv[1:]))
    if len(args)==4:
        run(*args)
    else:
        print(json.dumps(summarize(*args),indent=2))
