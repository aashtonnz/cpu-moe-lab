"""Fit on two calibration streams and benchmark six previously unused streams."""
import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import urllib.request
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from evaluate import export, load, digest
from train import dataset, SEEDS

N = 32768
SOURCES = json.loads((HERE/'sources.json').read_text())
CALIBRATION = ('alice','python')
TEST = tuple(k for k in SOURCES if k not in CALIBRATION)
MODES = ('neural','pilot','count','fixed','learned','memory')


def stage(folder, previous, labels):
    for name in labels:
        source = SOURCES[name]
        path = folder/(name+'.dat')
        if not path.exists() and (previous/path.name).exists():
            path = previous/path.name
        raw = path.read_bytes() if path.exists() else urllib.request.urlopen(source['url'],timeout=45).read()
        if hashlib.sha256(raw).hexdigest()!=source['sha256']:
            raise ValueError(f'Wrong input {name}')
        start = source['start']
        sample = raw[start:start+N+1]
        if len(sample)!=N+1:
            raise ValueError('Short stream')
        (folder/(name+'.sample')).write_bytes(sample)


def fit(data, mode):
    # Column 0 is a bias. Neural features and outputs never enter the memory-only fit.
    k = 7 if mode=='memory' else 8
    d = dict(memory=21, fixed=1, learned=25)[mode]
    x = torch.tensor(data[:,:d],dtype=torch.float64)
    y = torch.tensor(data[:,25:25+k],dtype=torch.float64)
    w = torch.zeros((k,d),dtype=x.dtype,requires_grad=True)
    opt = torch.optim.LBFGS([w], max_iter=80, line_search_fn='strong_wolfe')
    def closure():
        opt.zero_grad()
        log_mix = (x@w.T).log_softmax(dim=1)
        loss = -(log_mix+y.log()).logsumexp(dim=1).mean()+0.0001*w.square().sum()
        loss.backward()
        return loss
    opt.step(closure)
    result = np.zeros((8,25),np.float32)
    result[:k,:d] = (w.softmax(0) if mode=='fixed' else w).detach().numpy()
    if not np.isfinite(result).all():
        raise ValueError('Nonfinite weights')
    return result


def compile_runner(folder):
    lib = Path(torch.__file__).resolve().parent/'lib'
    exe = folder/'online'
    subprocess.run(['g++','-std=c++17','-O3','-march=native',str(HERE/'online.cpp'),
                    '-L'+str(lib),'-Wl,-rpath,'+str(lib),'-ltorch_cpu','-o',str(exe)],check=True)
    return exe


def main(folder,previous):
    torch.set_num_threads(1)
    folder.mkdir(exist_ok=True,parents=True)
    dataset(folder/'corpus.txt')
    stage(folder,previous,CALIBRATION)
    for seed in SEEDS:
        export(load(previous,seed,'stride0'),folder/f'{seed}_small.bin')
    exe = compile_runner(folder)
    env=dict(os.environ,MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
    subprocess.run([str(exe),str(folder),'fit'],env=env,check=True)
    for seed in SEEDS:
        data = np.concatenate([np.fromfile(folder/f'{seed}_{name}.train',np.float32).reshape(N,33)
                               for name in CALIBRATION])
        for m in ('fixed','learned','memory'):
            fit(data,m).tofile(folder/f'{seed}_{m}.weights')
    meta=dict(base='a4da7921c52d92244b48440adc96ac4bbfd4019f',cpu=next(line.split(':')[1].strip()
              for line in Path('/proc/cpuinfo').read_text().splitlines() if line.startswith('model name')),
              os=platform.platform(), gpu=None, threads=1, torch=torch.__version__, numpy=np.__version__,
              python=sys.version, gcc=subprocess.getoutput('g++ --version').splitlines()[0],
              samples=N, seeds=SEEDS, inputs=SOURCES, binary=digest(exe),
              checkpoints={p.name:digest(p) for p in previous.glob('seed*_stride0.pt')},
              frozen={p.name:digest(p) for p in [*folder.glob('*.weights'), HERE/'protocol.md',
                      HERE/'online.cpp',HERE/'run.py',HERE.parent/'stream.cpp']})
    (folder/'run.json').write_text(json.dumps(meta,indent=2)+'\n')
    print('Fits frozen',flush=True)
    stage(folder,previous,TEST)
    subprocess.run([str(exe),str(folder),'evaluate'],env=env,check=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('checkpoints',type=Path)
    args=parser.parse_args()
    main(args.output.resolve(),args.checkpoints.resolve())
