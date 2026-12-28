"""Test a literal key with 256 intervening bytes. Run after run.py."""
import argparse
import os
import random
import subprocess
from pathlib import Path
import torch
from run import HERE


def trials(competing=False):
    rng=random.Random(20261228)
    if competing:
        for _ in range(64):
            letters=b'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
            common=bytes(rng.choices(letters,k=5))+b'='
            keys=[bytes([c])+common for c in rng.sample(list(letters),4)]
            values=rng.sample(range(97,123),4)
            pairs=[key+bytes([value]) for key,value in zip(keys,values)]
            filler=bytes(rng.choices(b'abcdefghijklmnopqrstuvwxyz ',k=281))
            prefix=filler[:25]+b''.join(pairs)+filler[25:]
            for pair in pairs:
                yield prefix+pair
        return
    for _ in range(256):
        key=bytes(rng.choices(b'ABCDEFGHIJKLMNOPQRSTUVWXYZ',k=6))+b'='
        value=bytes([rng.randrange(97,123)])
        filler=bytes(rng.choices(b'abcdefghijklmnopqrstuvwxyz ',k=305))
        yield filler[:49]+key+value+filler[49:]+key+value


def recall(folder):
    lib=Path(torch.__file__).resolve().parent/'lib'
    exe=folder/'recall'
    subprocess.run(['g++','-std=c++17','-O3','-march=native',str(HERE/'recall.cpp'),
                    '-L'+str(lib),'-Wl,-rpath,'+str(lib),'-ltorch_cpu','-o',str(exe)],check=True)
    for label in ('recall','competing'):
        (folder/(label+'.sample')).write_bytes(b''.join(trials(label=='competing')))
        subprocess.run([str(exe),str(folder),label],check=True,
                   env=dict(os.environ,MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1'))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    recall(p.parse_args().folder.resolve())
