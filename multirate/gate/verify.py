"""Check the real streams against the CPU PyTorch network and the previous lookup."""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np
import torch

from run import SEEDS, CALIBRATION, N, TEST, load, digest, stage, HERE
from evaluate import reference
from train import dataset


def verify(folder, previous):
    torch.set_num_threads(1)
    meta=json.loads((folder/'run.json').read_text())
    for filename,expected in meta['checkpoints'].items():
        if digest(previous/filename)!=expected:
            raise ValueError('Changed network')
    stage(folder,previous,(*CALIBRATION,*TEST))
    dataset(folder/'corpus.txt')
    lib = Path(torch.__file__).resolve().parent/'lib'
    exe = folder/'original'
    subprocess.run(['g++','-O3','-march=native','-std=c++17',str(HERE.parent/'stream.cpp'),
                    '-L'+str(lib),'-Wl,-rpath,'+str(lib),'-ltorch_cpu','-o',str(exe)],check=True)
    errors=[]
    for doc in (*CALIBRATION,*TEST):
        src=folder/(doc+'.sample')
        data=torch.tensor(list(src.read_bytes()))
        if doc in TEST:
            target=folder/(doc+'.prior')
            subprocess.run([str(exe),str(folder),str(src),str(target)],check=True)
            lookup=np.fromfile(target,np.float32)
        for s in SEEDS:
            expected=reference(load(previous,s,'stride0'),data)
            if doc in TEST:
                actual=np.fromfile(folder/f'{s}_{doc}_neural.prob',np.float32)
                blended=np.fromfile(folder/f'{s}_{doc}_pilot.prob',np.float32)
                np.testing.assert_array_equal(blended,0.5*(actual+lookup))
            else:
                actual=np.fromfile(folder/f'{s}_{doc}.train',np.float32).reshape(N,33)[:,-1]
            np.testing.assert_allclose(actual,expected,atol=2e-5,rtol=2e-4)
            errors.append(float(np.abs(actual-expected).max()))
    print(len(errors)*N,'neural probabilities. Max absolute difference',max(errors))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('checkpoints',type=Path)
    args=p.parse_args()
    verify(args.folder.resolve(),args.checkpoints.resolve())
