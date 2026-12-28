"""Independent client replay from every model round, before any manual grades."""
from live107 import *
import re,statistics,math,csv,bisect
from score98 import stream,REF,ends,Tokenizer,ALPHABET


def verify(name):
    for item in (ROOT/(name+'.sha256')).read_text().splitlines():
        digest,path=item.split()
        assert sha(ROOT.parents[1]/path)==digest,path


def key(i,text):
    return hashlib.sha256(f'107/{i}/{text.strip()}'.encode()).hexdigest()[:12]


def check(r,tok,expected=None):
    n=len(r['sizes'])
    serial=r['mode']=='S'
    if expected is not None:
        assert n==len(expected)
        assert r['digest']==[hashlib.sha256(p).hexdigest() for p in expected]
        ids=[tok.encode(p.decode(),add_special_tokens=False).ids for p in expected]
        assert r['sizes']==list(map(len,ids))
        common=0
        if n>1:
            while common<min(r['sizes'])-1 and len({t[common] for t in ids})==1:
                common+=1
        assert r['common']==common
    blocks=[bytearray() for _ in range(n)]
    histories=[[] for _ in range(n)]
    finished=['']*n
    pending=[]
    schedule=[]
    hidden=[]
    event=0
    last=0
    shown=b''
    delay=[]
    for j,(ts,line) in enumerate(r['rounds']):
        assert last<=ts<=r['end_ns']
        active=[a for a,x in enumerate(finished) if not x]
        assert active
        rows=parse('round '+line)
        assert [a for a,y,p in rows]==(active[:1] if serial else active)
        for a,y,p in rows:
            if y==-1:
                assert p==b''
                finished[a]='eog'
            else:
                t=tok.id_to_token(y)
                assert y>=0 and t and bytes(ALPHABET[c] for c in t)==p
                histories[a].append(y)
                pending.append((a,ts,j))
                blocks[a].extend(p)
                if len(histories[a])==r['cap']:
                    finished[a]='cap'
        # Reconstruct the entire deliverable prefix, independent of Ordered.
        front=next((a for a,v in enumerate(finished) if not v),n)
        available=b'\n\n'.join(b for b in blocks[:front+1] if b)
        assert available.startswith(shown)
        last=ts
        if len(available)>len(shown):
            where,bytes_total,delivered=r['events'][event]
            assert (where,bytes_total)==(j,len(available)) and ts<=delivered<=r['end_ns']
            delay.extend(delivered-t for a,t,idx in pending if a<=front and idx<j)
            pending=[(a,t,idx) for a,t,idx in pending if a>front]
            event+=1
            last=delivered
        shown=available
        hidden.append(len(pending))
        schedule.append([ts,sum(map(len,histories)),len(pending),len(shown)])
    assert all(finished) and r['status']==finished and event==len(r['events'])
    assert r['hex']==shown.hex() and not pending
    return dict(parts=[b.decode(errors='replace') for b in blocks],ids=histories,schedule=schedule,
                delayed=sum(d>0 for d in delay),max_wait=max(delay,default=0),backlog=max(hidden,default=0))


def records(d,ref):
    for name in ('calibrate','design','lock'):
        verify(name)
    assert sha(ref)==REF
    tok=Tokenizer.from_file(str(ref))
    meta=json.loads((d/'meta.json').read_text())
    assert (meta['small'],meta['large'],meta['base'])==(SMALL,LARGE,BASE)
    assert meta['trace']==sha(d/'live.jsonl') and meta['lock']==sha(ROOT/'lock.sha256')
    cases=requests()
    pairs=[]
    for line,(i,m) in zip((d/'live.jsonl').read_text().splitlines(),jobs(),strict=True):
        r=json.loads(line)
        assert (r['i'],r['m'])==(i,m)
        assert r['mode']==('S' if m=='serial' else 'B')
        assert r['cap']==(320 if m in ('direct','large') else 80)
        trace=check(r,tok,prompts(cases[i],m))
        pairs.append((r,trace))
    return tok,pairs


def calibration(d,tok):
    trio=json.loads((d/'control.json').read_text())
    checked=[check(r,tok)['parts'] for r in trio]
    assert checked[0]==checked[1]==['RED','BLUE','GREEN','PINK']
    assert checked[2]==['RED','BLUE','GOLD','PINK']
    data=json.loads((d/'calibration.json').read_text())
    assert data['binary']==json.loads((d/'meta.json').read_text())['binary']
    xs=data['rows']
    assert len(xs)==15
    out={}
    for n in [1,2,4,8,16]:
        runs=sorted([x for x in xs if x['n']==n],key=lambda x:x['j'])
        assert [x['j'] for x in runs]==[0,1,2]
        for row in runs:
            ns=row['ns']
            assert len(ns)==33 and all(a<b for a,b in zip([0]+ns,ns+[row['end_ns']]))
        v=[n*32e9/(x['ns'][-1]-x['ns'][0]) for x in runs]
        out[str(n)]=dict(rates=v,median=statistics.median(v))
    return out


if __name__=='__main__':
    tok,rows=records(*map(Path,sys.argv[1:3]))
    calibration(Path(sys.argv[1]),tok)
    msgs=set()
    for r,_ in rows:
        s=bytes.fromhex(r['hex']).decode(errors='replace').strip()
        msgs.add((r['i'],key(r['i'],s),s))
    for i,k,s in sorted(msgs):
        print(i,k,repr(s))
