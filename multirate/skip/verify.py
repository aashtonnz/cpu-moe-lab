"""Replay continuous neural probabilities and reconstruct all conditional blends."""
import argparse
import os
import subprocess
from pathlib import Path

import numpy as np
import torch
from run import HERE, B, N, SEEDS, SOURCES, MODES, features, prepare


def blend(z,w,k):
    logits=z[:,:25]@w[:k].T
    score=np.exp(logits-logits.max(1,keepdims=True))
    return (score*z[:,25:25+k]).sum(1)/score.sum(1)


def choices(mode,score,cutoff,spread):
    used=0
    result=[]
    n=len(score)
    for i,v in enumerate(score):
        if mode=='full': active=True
        elif mode=='local': active=False
        elif mode=='alternate': active=i%2==0
        elif mode=='early': active=i<n//2
        elif mode=='threshold': active=i==0 or v>cutoff
        else:
            left=n//2-used
            pressure=(used-.5*i)/max(1,n/16)
            active=left>0 and (i==0 or left==n-i or v>cutoff+pressure*spread)
        used+=int(active)
        result.append(bool(active))
    return np.array(result)


def verify(folder):
    prepare(folder)
    lib=Path(torch.__file__).resolve().parent/'lib'
    exe=folder/'reference'
    subprocess.run(['g++','-O3','-march=native','-std=c++17',str(HERE/'reference.cpp'),
                    '-L'+str(lib),'-Wl,-rpath,'+str(lib),'-ltorch_cpu','-o',str(exe)],check=True)
    errors=[]
    resumed=[]
    for s in SEEDS:
        rule=np.loadtxt(folder/f'{s}_rule.txt')
        full,local=[np.fromfile(folder/f'{s}_{m}.weights',np.float32).reshape(8,25).astype(float)
                    for m in ('learned','memory')]
        if np.any(local[:,21:]):
            raise ValueError('Local rule uses neural features')
        for doc in SOURCES:
            subprocess.run([str(exe),str(folder),str(s),doc],check=True,
                           env=dict(os.environ,MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1'))
            prefix=folder/f'{s}_{doc}'
            z=np.fromfile(str(prefix)+'.f32',np.float32,count=N*33).reshape(N,33).astype(float)
            x=features(z,(folder/(doc+'.sample')).read_bytes())
            gains=np.r_[0,x[:-1]@rule[:26]]
            resume=np.clip(x@rule[26:52],0,20)
            mem=blend(z,local,7)
            for mode in MODES:
                key=str(prefix)+'_'+mode
                decisions=np.loadtxt(key+'.route',delimiter=',')
                active=choices(mode,gains,*rule[-2:])
                np.testing.assert_array_equal(decisions[:,1],active)
                if mode in ('threshold','budget'):
                    np.testing.assert_allclose(decisions[:,2],gains,rtol=1e-9,atol=1e-10)
                # Reset neural state every block. Only its error average carries across.
                # Whenever neural inference resumes, replace its average by the estimate.
                if mode=='budget':
                    indices=np.flatnonzero(active[1:] & ~active[:-1])
                    resumed.extend(abs(resume[indices]-z[(indices+1)*B,21]))
                on=np.repeat(active,B)
                adjusted=z.copy()
                recent=0.
                for i in range(N):
                    if not on[i]: continue
                    if i and not on[i-1]:
                        recent=resume[i//B-1]
                    elif i:
                        recent=(31*recent-np.log(max(z[i-1,32],1e-30)))/32
                    adjusted[i,21]=recent
                expected=np.where(on,blend(adjusted,full,8),mem)
                actual=np.fromfile(key+'.prob',np.float32)
                np.testing.assert_allclose(actual,expected,rtol=5e-5,atol=2e-10)
                errors.append(float(np.abs(actual-expected).max()))
    return dict(decisions=len(errors)*N//B,probabilities=len(errors)*N,
                max_error=max(errors),budget_resumptions=len(resumed),
                mean_resume_error_nats=float(np.mean(resumed)))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    print(verify(parser.parse_args().folder.resolve()))
