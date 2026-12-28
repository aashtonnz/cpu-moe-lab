"""Estimate activity using separate calibration prompts and physically shrink the GGUF."""
from pathlib import Path
import json,hashlib,sys,subprocess,contextlib,random,platform
from time import perf_counter_ns as now
import numpy as np
ROOT=Path(__file__).resolve().parent
EXE=Path('build-stage2/out/channels')
BASE='63472926cfc832d0ffd6bfe7da9217e630381d14'
SMALL='bf9c70678aff2a6ee2152b6fef4b2993892eae6449d056cf77cc1e34072424b3'
QWEN='3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597'
L,W,G=16,6912,32

def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def chat(s,large=False):
    return (('' if large else '<|startoftext|>')+'<|im_start|>user\n'+s+'<|im_end|>\n<|im_start|>assistant\n').encode()


@contextlib.contextmanager
def server(model,mode,aux,log):
    with log.open('xb') as f,subprocess.Popen([EXE,model,mode,aux],stdin=-1,stdout=-1,stderr=f) as p:
        try:
            assert p.stdout.readline()==b'ready\n'
            yield p
        finally:
            p.stdin.close()
        assert p.wait()==0


def ask(p,q,s,cap,large=False):
    start=now()
    prompt=chat(s,large)
    p.stdin.write(f'{q} {cap} {len(prompt)}\n'.encode()+prompt)
    p.stdin.flush()
    seq=[]
    visible=bytearray()
    while True:
        line=p.stdout.readline()
        if line.startswith(b'end '):
            end=now()-start
            _,n,count,stop,selection,kib=line.split()
            break
        assert line,'backend stopped'
        y,b=line.decode().rstrip('\n').split(' ')
        visible.extend(bytes.fromhex(b))
        seq.append([int(y),len(visible),now()-start])
    assert int(count)==len(seq)+int(stop==b'eog')
    return dict(i=q,cap=cap,prompt=int(n),digest=hashlib.sha256(prompt).hexdigest(),stop=stop.decode(),
                steps=int(count),selector_ns=int(selection),kib=int(kib),events=seq,hex=visible.hex(),end_ns=end)


def rank(f):
    a=np.fromfile(f,dtype=[('n','<i4'),('v','<f8',W)])
    assert len(a)==L and min(a['n'])>0 and np.isfinite(a['v']).all()
    energy=a['v'].reshape(L,W//G,G).sum(-1)
    order=np.argsort(-energy,kind='stable')
    return order,a['n'].tolist()


def mask(order,pct):
    rank=np.argsort(order)
    return np.repeat((rank<(W//G*pct//100)).astype('u1'),G,axis=1)


def fit(model,d):
    assert sha(model)==SMALL
    training=(ROOT.parent/'parallel/training.txt').read_text().splitlines()
    assert len(training)==48
    begin=now()
    with server(model,'train',d/'energy.bin',d/'train.log') as p:
        counts=[ask(p,i,q,9)['steps'] for i,q in enumerate(training)]
    cost=now()-begin
    order,n=rank(d/'energy.bin')
    data=dict(base=BASE,binary=sha(EXE),model=SMALL,calibration_ns=cost,steps=counts,positions=n,
              order=order.tolist(),energy=sha(d/'energy.bin'),models={})
    for pct in (25,75):
        p=d/f'{pct}.mask'
        f=d/f'{pct}.gguf'
        p.write_bytes(mask(order,pct).tobytes())
        t=now()
        out=subprocess.check_output([EXE,model,'compact',p,f])
        elapsed=now()-t
        k,total,ffn,other,remain,size=map(int,out.split())
        assert size==f.stat().st_size and k==W*pct//100 and remain==other+ffn*pct//100
        data['models'][str(pct)]=dict(width=k,total=total,ffn=ffn,other=other,remain=remain,
                                       file_bytes=size,model=sha(f),mask=sha(p),build_ns=elapsed)
    (d/'fit.json').write_text(json.dumps(data,separators=(',',':'))+'\n')


if __name__=='__main__':
    fit(*map(Path,sys.argv[1:]))
