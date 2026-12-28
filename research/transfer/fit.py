"""Supervised scalar readouts. No test inputs are used in fitting."""
import json
import sys
import numpy as np
from pathlib import Path
from data93 import pairs,sha

TYPES=[('bg','<f8'),('b','<f4',2560),('sg','<f8'),('s','<f4',1024)]


def ridge(x,y):
    # Standardise across the 48 questions, solve ridge in the dual.
    x=x.astype(np.float64)
    mu=x.mean(0)
    scale=np.maximum(x.std(0),1.e-6)
    z=(x-mu)/scale
    gram=z@z.T
    a=np.linalg.solve(gram+np.eye(len(y))*x.shape[1]*0.1,y-y.mean())
    w=z.T@a/scale
    return np.r_[w,y.mean()-mu@w]


def fit(folder):
    states=np.fromfile(folder/'states.bin',dtype=TYPES)
    train=pairs('train')
    assert (folder/'train.in').read_text()==''.join(s+'\n' for s,*_ in train)
    y=np.array([v for _,v,_ in train])
    assert len(states)==len(train)==48 and y.sum()==0
    with (folder/'readout.bin').open('wb') as f:
        for key in ['b','s']:
            w=ridge(states[key],y)
            assert np.isfinite(w).all()
            w.astype('<f8').tofile(f)
    stats=dict(states=sha(folder/'states.bin'),weights=sha(folder/'readout.bin'),examples=len(y),numpy=np.__version__)
    (folder/'fit.json').write_text(json.dumps(stats,indent=2)+'\n')
    print(stats)


if __name__=='__main__':
    fit(Path(sys.argv[1]))
