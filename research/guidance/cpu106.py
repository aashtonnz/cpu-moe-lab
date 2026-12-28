"""Single sequence. A refresh includes every token since the previous refresh."""
from pathlib import Path
import hashlib,sys,json,subprocess,random,contextlib
import numpy as np
from time import perf_counter_ns as clock
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'parallel'))
from fit import read,sha
EXE=Path('build-stage2/out/guide')
MODEL='9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031'
TRAIN='2143c1334b7d42ebc3273e452141e42098ea420b02999c93dac415af97e8dc32'
BASE='b16ae75593b0ab858a6dae27489fb5b4c3f669b4'

@contextlib.contextmanager
def server(model,log):
    assert sha(model)==MODEL
    with log.open('xb') as f,subprocess.Popen([EXE,model],stdin=-1,stdout=-1,stderr=f) as p:
        try:
            assert p.stdout.readline()==b'ready\n'
            def ask(x,send=True):
                initial=isinstance(x,str)
                if initial:
                    assert '\n' not in x
                    line=('P ' if send else 'Q ')+x
                else:
                    line=('B ' if send else 'T ')+' '.join(map(str,x))
                p.stdin.write((line+'\n').encode())
                p.stdin.flush()
                token,n,used,rss=map(int,p.stdout.readline().split())
                if not initial:
                    assert n==len(x)
                state=np.frombuffer(p.stdout.read(4096),'<f4').copy() if send else None
                assert not send or state.shape==(1024,)
                return token,state,n,used,rss
            yield ask
        finally:
            p.stdin.close()
        assert p.wait()==0

def sweep(model,h,out):
    assert sha(h)==TRAIN
    tokens=read(h)['t'][:128].tolist()
    runs=[]
    order=[(r,k) for r in range(3) for k in (1,2,4,8,16,32)]
    random.Random(106).shuffle(order)
    with server(model,out/'sweep.log') as ask:
        for r,k in [(-1,8)]+order:
            _,x,n,_,_=ask("Explain why a mirror reflects light.")
            times=[]
            for i in range(0,128,k):
                t=clock()
                _,x,_,used,_=ask(tokens[i:i+k])
                times.append(clock()-t)
                assert used==n+i+k and np.isfinite(x).all()
            if r>=0:
                runs.append(dict(k=k,r=r,ns=times))
                print(r,k,round(sum(times)/128e6,3),flush=True)
    (out/'sweep.json').write_text(json.dumps(dict(model=MODEL,train=TRAIN,binary=sha(EXE),runs=runs))+'\n')

if __name__=='__main__':
    sweep(*map(Path,sys.argv[1:]))
