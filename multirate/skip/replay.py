"""Reproduce the frozen benchmark from the smaller release archive."""
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
import numpy as np
import torch

from run import HERE, SEEDS, digest, export, fit, load, prepare


def replay(saved, checkpoints, folder):
    if folder in (saved,checkpoints) or (folder/'run.json').exists():
        raise ValueError('Use a fresh output folder')
    folder.mkdir(parents=True,exist_ok=True)
    torch.set_num_threads(1)
    original=json.loads((saved/'run.json').read_text())
    for s in SEEDS:
        name=f'seed{s}_stride0.pt'
        if digest(checkpoints/name)!=original['frozen'][name]:
            raise ValueError('Unexpected network')
        export(load(checkpoints,s,'stride0'),folder/f'{s}_small.bin')
        for suffix in ('fit.npy','rule.txt','learned.weights','memory.weights'):
            name=f'{s}_{suffix}'
            if digest(saved/name)!=original['frozen'][name]:
                raise ValueError('Unexpected fitting inputs')
            shutil.copyfile(saved/name,folder/name)
        np.testing.assert_allclose(fit(np.load(folder/f'{s}_fit.npy')),
                                   np.loadtxt(folder/f'{s}_rule.txt'),rtol=1e-8,atol=1e-9)
    lib=Path(torch.__file__).resolve().parent/'lib'
    exe=folder/'route'
    subprocess.run(['g++','-O3','-march=native','-std=c++17',str(HERE/'route.cpp'),
                    '-L'+str(lib),'-Wl,-rpath,'+str(lib),'-ltorch_cpu','-o',str(exe)],check=True)
    meta=dict(original,cpu=next(l.split(':')[1].strip() for l in Path('/proc/cpuinfo').read_text().splitlines()
                               if l.startswith('model name')),predictor=digest(exe), torch=torch.__version__,
              python=sys.version,numpy=np.__version__,compiler=subprocess.getoutput('g++ --version').splitlines()[0],
              replay_of=original['predictor'])
    prepare(folder)
    (folder/'run.json').write_text(json.dumps(meta,indent=2)+'\n')
    subprocess.run([str(exe),str(folder)],check=True,
                   env=dict(os.environ,MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1'))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('saved','checkpoints','folder'):
        p.add_argument(key,type=Path)
    a=p.parse_args()
    replay(a.saved.resolve(),a.checkpoints.resolve(),a.folder.resolve())
