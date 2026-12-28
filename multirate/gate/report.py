"""Reconstruct decisions, validate saved test traces and summarize paired timings offline."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import mean, median

import numpy as np

from run import TEST, MODES, N, SEEDS, digest
from recall import trials

ALL = MODES + ('count64','learned64','memory64')
GROUPS = {'books': TEST[:3], 'code': TEST[3:]}


def read_csv(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def timing(rows):
    result={}
    for row in rows:
        s,doc,r,j,m,t=(int(row['seed']),row['doc'],int(row['round']),
                       int(row['position']),row['mode'],float(row['ns_per_byte']))
        k=s,doc,r,m
        if (s not in SEEDS or doc not in TEST or r not in range(6) or j not in range(6)
                or m!=MODES[(r+(0,1,5,2,4,3)[j])%6] or k in result
                or not math.isfinite(t) or t<=0):
            raise ValueError('Bad timing row '+str(row))
        result[k]=t
    if len(result)!=len(SEEDS)*len(TEST)*36:
        raise ValueError('Missing timing rows')
    return result


def softmax(x):
    e=np.exp(x-x.max(axis=1,keepdims=True))
    return e/e.sum(axis=1,keepdims=True)


def trace(folder,s,doc):
    base=folder/f'{s}_{doc}'
    z=np.fromfile(str(base)+'_input.f32',np.float32).reshape(N,33).astype(np.float64)
    if not np.isfinite(z).all() or not np.all(z[:,0]==1):
        raise ValueError('Bad feature matrix')
    prob=z[:,25:]
    np.testing.assert_allclose(z[1:,14:22],z[:-1,14:22]*(31/32)-np.log(np.maximum(prob[:-1],1e-30))/32,
                               atol=2e-6,rtol=2e-6)
    scores={}
    net_share={}
    for m in ALL:
        p=np.fromfile(str(base)+'_'+m+'.prob',np.float32).astype(np.float64)
        if p.shape!=(N,) or not np.all((p>0)&(p<=1.00001)):
            raise ValueError('Invalid probabilities')
        if m in ('learned','memory','fixed'):
            w=np.fromfile(folder/f'{s}_{m}.weights',np.float32).reshape(8,25).astype(np.float64)
            k=7 if m=='memory' else 8
            if m=='memory' and (np.any(w[:,21:]) or np.any(w[7])):
                raise ValueError('Memory depends on neural features')
            if m=='fixed':
                if np.any(w[:,1:]) or np.any(w[:,0]<0) or not np.isclose(w[:,0].sum(),1):
                    raise ValueError('Invalid fixed weights')
                weights=w[:,0][None,:]
            else:
                weights=softmax(z[:,:25]@w[:k].T)
            np.testing.assert_allclose(p,(weights*prob[:,:k]).sum(axis=1),rtol=3e-5,atol=1e-12)
            if k==8:
                net_share[m]=float(weights[:,7].mean())
        elif m in ('count','neural'):
            np.testing.assert_array_equal(p,prob[:,6 if m=='count' else 7])
        if m.endswith('64'):
            full=np.fromfile(str(base)+'_'+m[:-2]+'.prob',np.float32)
            np.testing.assert_array_equal(p[:64],full[:64])
        scores[m]=float(-np.log2(p).mean())
    return scores,net_share


def retrieval(rows,competing=False):
    raw=list(trials(competing))
    seen={}
    for r in rows:
        s,i,m,reset=int(r['seed']),int(r['trial']),r['mode'],int(r['reset'])
        key=s,i,m,reset
        if (s not in SEEDS or i not in range(256) or m not in ('count','memory','learned','neural')
                or reset not in (0,64) or raw[i][-1]!=int(r['target']) or key in seen
                or int(r['guess']) not in range(256) or not 0<float(r['probability'])<=1):
            raise ValueError('Invalid recall record')
        seen[key]=(int(r['guess'])==int(r['target']),float(r['probability']))
    if len(seen)!=4096:
        raise ValueError('Incomplete recall records')
    for s in SEEDS:
        for i in range(256):
            if seen[s,i,'neural',0]!=seen[s,i,'neural',64]:
                raise ValueError('Neural resets failed')
    return {m:[[sum(seen[s,i,m,r][0] for i in range(256)) for s in SEEDS]
                for r in (0,64)] for m in ('count','memory','learned','neural')}


def evictions(rows):
    # Replay every insertion in the seven-byte bank, including the final observed byte.
    def slot(key):
        return (int.from_bytes(key,'big')*11400714819323198485 % (1<<64)) >> 50
    missed={int(r['trial']) for r in rows if r['mode']=='memory' and r['seed']=='17'
            and r['reset']=='0' and r['target']!=r['guess']}
    evicted=[]
    for trial,x in enumerate(trials(True)):
        key=x[313:320]
        index=slot(key)
        last=max(t for t in range(313) if slot(x[t:t+7])==index)
        if x[last:last+7]!=key:
            evicted.append(trial)
    return dict(memory_misses=sorted(missed),key_evicted=evicted)


def check_sample(path, competing):
    if path.read_bytes()!=b''.join(trials(competing)):
        raise ValueError('Changed recall input')


def report(folder):
    check_sample(folder/'recall.sample',False)
    check_sample(folder/'competing.sample',True)
    meta=json.loads((folder/'run.json').read_text())
    for filename,h in meta['frozen'].items():
        if filename.endswith('.weights') and digest(folder/filename)!=h:
            raise ValueError('Changed fitted parameters')
    times=timing(read_csv(folder/'timing.csv'))
    quality={}
    shares={}
    for s in SEEDS:
        for doc in TEST:
            quality[s,doc],shares[s,doc]=trace(folder,s,doc)
    for doc in TEST:
        for m in ('count','count64'):
            if quality[17,doc][m]!=quality[41,doc][m]:
                raise ValueError('Count baseline changed between seeds')
    result={'groups':{},'recall_hits_full_then_reset':retrieval(read_csv(folder/'recall.csv')),
            'competing_hits_full_then_reset':retrieval(read_csv(folder/'competing.csv'),True),
            'competing_diagnostic':evictions(read_csv(folder/'competing.csv')),
            'individual':{f'{s}_{d}':dict(bpb=v,neural_share=shares[s,d]) for (s,d),v in quality.items()}}
    for label,docs in GROUPS.items():
        pairs=[(s,d) for d in docs for s in SEEDS]
        cost=lambda a,b:[times[s,d,r,a]/times[s,d,r,b] for s,d in pairs for r in range(6)]
        bpb={m:mean(quality[k][m] for k in pairs) for m in ALL}
        us={m:median(times[s,d,r,m] for s,d in pairs for r in range(6))/1000 for m in MODES}
        ratio=median(cost('learned','fixed'))
        result['groups'][label]=dict(bpb=bpb,us=us,learned_over_fixed_time=ratio,
             faster_memory_factor=median(cost('learned','memory')),
             better_than_fixed=sum(quality[k]['learned']<quality[k]['fixed'] for k in pairs),
             learned_net_share=mean(shares[k]['learned'] for k in pairs),
             fixed_net_share=mean(shares[k]['fixed'] for k in pairs),
             meets_quality_and_time=(ratio<=1.1 and bpb['learned']<bpb['fixed']))
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    print(json.dumps(report(parser.parse_args().folder),indent=2))
