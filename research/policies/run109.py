from rule109 import *
import sys,platform,subprocess,random,contextlib
from time import perf_counter_ns as now
ROOT=Path(__file__).resolve().parent
EXE=Path('build-stage2/out/decide109')
MODEL='3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597'
BASE='2b0559b908cabb68e206397cc99ad8415ce0a8a8'
def sha(p):
    with Path(p).open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
def jobs(docs):
    r=random.Random(10901)
    order=list(range(len(docs)))
    r.shuffle(order)
    for j,i in enumerate(order):
        for m in (['reuse','direct'] if j%2 else ['direct','reuse']):
            for v in range(2):
                for c,case in enumerate(docs[i]['cases']):
                    yield i,m,v,c,case

def ask(proc,s,cap,reset):
    t=now()
    proc.stdin.write(f'{int(reset)} {cap} {len(s)}\n'.encode()+s)
    proc.stdin.flush()
    raw=proc.stdout.readline().decode()
    output,picks,ids=raw.split('|')
    n,same,stop,rss,text,*extra=output.split()
    return dict(sha=digest(s),n=int(n),reuse=int(same),stop=stop,rss=int(rss),hex=text[1:],
                scores=list(map(float,extra[:3])),best=int(extra[-1]) if extra else None,
                tokens=list(map(int,picks.split())),ids=list(map(int,ids.split())),ns=now()-t)

def run(q,d):
    assert sha(q)==MODEL
    for line in (ROOT/'lock.sha256').read_text().splitlines():
        h,file=line.split()
        assert sha(file)==h
    docs=json.loads((ROOT/'policies.json').read_text())
    db=d/'memory'
    db.mkdir()
    b=sha(EXE)
    memory=Memory(db,MODEL+b)
    t=now()
    with (d/'backend.log').open('xb') as f,subprocess.Popen([EXE,q],stdin=-1,stdout=-1,stderr=f) as p:
        ready,*labels=p.stdout.readline().decode().split()
        assert ready=='ready' and len(labels)==3
        loaded=now()-t
        warm=ask(p,chat('Is rain wet? Reply Y or N.'),0,True)
        meta=dict(labels=list(map(int,labels)),load_ns=loaded,warm=warm,model=MODEL,binary=b,base=BASE,
                  lock=sha(ROOT/'lock.sha256'),cpu=next(x for x in Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),
                  platform=platform.platform(),python=platform.python_version(),threads=4,gpu=None)
        file=d/'events.jsonl'
        with file.open('x') as log:
            for i,m,v,c,case in jobs(docs):
                start=now()
                policy=intro(docs[i],v)
                reset=v==0 and c==0
                if m=='direct':
                    call=ask(p,direct_prompt(policy,case),0,reset)
                    answer=bytes.fromhex(call['hex']).decode()
                    key=None
                else:
                    answer,call,key=memory.lookup(policy,case,lambda prompt:ask(p,prompt,64,reset))
                packet=json.dumps({'decision':answer}).encode()
                assert json.loads(packet)['decision']==answer
                dt=now()-start
                row=dict(i=i,m=m,v=v,c=c,case=case,answer=answer,call=call,key=key,ns=dt)
                print(json.dumps(row,separators=(',',':')),file=log,flush=True)
                if c==len(docs[i]['cases'])-1:
                    print(i,m,v,'done',flush=True)
        p.stdin.close()
        assert p.wait()==0
    meta['events']=sha(file)
    (d/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')

if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
