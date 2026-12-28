"""Independent linear forecasts at offsets 1, 2 and 3 after the known next token."""
import hashlib
import json
import sys
from pathlib import Path
import numpy as np


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def read(path):
    with path.open('rb') as f:
        d=int(np.fromfile(f,'<i4',1)[0])
        assert d==1024 and (path.stat().st_size-4)%(8+4*d)==0
        return np.fromfile(f,dtype=[('q','<i4'),('t','<i4'),('x','<f4',(d,))])


def fit(folder):
    r=read(folder/'hidden.bin')
    assert np.array_equal(np.unique(r['q']),np.arange(1,49))
    # All three labels must belong to this same completion.
    i=np.flatnonzero(r['q'][:-3]==r['q'][3:])
    labels,counts=np.unique(r['t'],return_counts=True)
    vocab=labels[np.argsort(-counts,kind='stable')[:384]]
    x=r['x'][i].astype(float)
    x=np.column_stack((x,np.ones(len(x))))
    mu=x.mean(0)
    mu[-1]=0
    scale=np.maximum(x.std(0),1e-6)
    scale[-1]=1
    z=(x-mu)/scale
    gram=z.T@z
    gram[:-1,:-1]+=len(x)*0.25*np.eye(len(mu)-1)
    target=np.column_stack([r['t'][i+k,None]==vocab for k in range(1,4)])
    w=np.linalg.solve(gram,z.T@target)/scale[:,None]
    w[-1]-=mu@w
    assert np.isfinite(w).all()
    with (folder/'heads.bin').open('wb') as f:
        vocab.astype('<i4').tofile(f)
        w.T.astype('<f4').tofile(f)
    stats=dict(completions=48,states=len(r),examples=len(i),classes=len(vocab),
               distinct=len(labels),coverage=float(np.isin(r['t'],vocab).mean()),
               hidden=sha(folder/'hidden.bin'),heads=sha(folder/'heads.bin'),numpy=np.__version__)
    (folder/'fit.json').write_text(json.dumps(stats,indent=2)+'\n')
    print(stats)


if __name__=='__main__':
    fit(Path(sys.argv[1]))
