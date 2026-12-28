"""Train the block selector on previous runs, freeze, then evaluate new streams."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import urllib.request

import numpy as np
import torch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from evaluate import export,load,digest
from train import SEEDS

TRAIN=('pride','sherlock','frankenstein','requests','flask','numpy')
SOURCES=json.loads((HERE/'sources.json').read_text())
MODES=('full','local','alternate','early','budget','threshold')
N=16384
B=64


def features(z,sample):
    raw=np.frombuffer(sample[:N],np.uint8)
    classes=np.column_stack([((raw>=65)&(raw<=90))|((raw>=97)&(raw<=122)),
                             np.isin(raw,[9,10,13,32]),(raw>=48)&(raw<=57),raw>=128])
    items=np.column_stack((z[:N,:21],classes)).astype(np.float64)
    return np.column_stack((items.reshape(-1,B,25).mean(1),1/np.sqrt(np.arange(1,N//B+1))))


def calibration(previous,seed):
    blocks=[]
    for doc in TRAIN:
        prefix=previous/f'{seed}_{doc}'
        z=np.fromfile(str(prefix)+'_input.f32',np.float32).reshape(-1,33)
        x=features(z,(previous/(doc+'.sample')).read_bytes())
        def loss(name):
            p=np.fromfile(str(prefix)+'_'+name+'.prob',np.float32)[:N].astype(np.float64)
            return -np.log2(p.reshape(-1,B)).mean(1)
        benefit=loss('memory')-loss('learned')
        # Predict the NEXT block from the just-completed block. Never cross files.
        blocks.append(np.column_stack((x[:-1],benefit[1:],z[B-1:N-B:B,21])))
    return np.concatenate(blocks)


def fit(data):
    x,y=data[:,1:26],data[:,26:]
    mean=x.mean(0)
    scale=np.maximum(x.std(0),1e-8)
    v=(x-mean)/scale
    coef=np.linalg.solve(v.T@v+50*np.eye(v.shape[1]),v.T@(y-y.mean(0)))/scale[:,None]
    w=np.vstack((y.mean(0)-mean@coef,coef))
    score=data[:,:26]@w[:,0]
    return np.r_[w.T.ravel(),np.median(score),score.std()]


def prepare(folder):
    for doc,spec in SOURCES.items():
        p=folder/(doc+'.dat')
        raw=p.read_bytes() if p.exists() else urllib.request.urlopen(spec['url'],timeout=45).read()
        if hashlib.sha256(raw).hexdigest()!=spec['sha256']:
            raise ValueError('Source changed '+doc)
        start=spec['offset']
        (folder/(doc+'.sample')).write_bytes(raw[start:start+N+1])


def main(folder,previous,checkpoints):
    folder.mkdir(exist_ok=True,parents=True)
    torch.set_num_threads(1)
    inputs=[]
    for seed in SEEDS:
        net=load(checkpoints,seed,'stride0')
        inputs.append(checkpoints/f'seed{seed}_stride0.pt')
        export(net,folder/f'{seed}_small.bin')
        for name in ['memory','learned']:
            p=previous/f'{seed}_{name}.weights'
            shutil.copyfile(p,folder/p.name)
        data=calibration(previous,seed)
        np.save(folder/f'{seed}_fit.npy',data)
        np.savetxt(folder/f'{seed}_rule.txt',fit(data))
    lib=Path(torch.__file__).resolve().parent/'lib'
    exe=folder/'route'
    subprocess.run(['g++','-O3','-march=native','-std=c++17',str(HERE/'route.cpp'),
                    '-L'+str(lib),'-Wl,-rpath,'+str(lib),'-ltorch_cpu','-o',str(exe)],check=True)
    inputs+=list(folder.glob('*.weights'))+list(folder.glob('*rule.txt'))+list(folder.glob('*fit.npy'))
    inputs+=[HERE/p for p in ['run.py','route.cpp','protocol.md','sources.json','../gate/online.cpp','../stream.cpp']]
    meta=dict(base='89aa33878aa4523d8c1f34f644923071ba65930a',sources=SOURCES,training=TRAIN,
              frozen={p.name:digest(p) for p in inputs}, predictor=digest(exe),threads=1,gpu=None,
              cpu=next(l.split(':')[1].strip() for l in Path('/proc/cpuinfo').read_text().splitlines()
                       if l.startswith('model name')),seeds=SEEDS,n=N,block=B,torch=torch.__version__,
              python=sys.version,numpy=np.__version__,compiler=subprocess.getoutput('g++ --version').splitlines()[0])
    (folder/'run.json').write_text(json.dumps(meta,indent=2)+'\n')
    print('Frozen',flush=True)
    prepare(folder)
    subprocess.run([str(exe),str(folder)],check=True,
                   env=dict(os.environ,MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1'))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('folder','previous','checkpoints'):
        p.add_argument(name,type=Path)
    args=p.parse_args()
    main(args.folder.resolve(),args.previous.resolve(),args.checkpoints.resolve())
