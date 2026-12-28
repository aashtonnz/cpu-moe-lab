"""Check the raw decisions, timings, continuations and scores, then summarize."""
import csv
import json
import argparse
import math
from statistics import median, mean
from pathlib import Path

import numpy as np
from run import B, N, MODES, SOURCES, SEEDS, fit, digest

DOMAINS={'books':tuple(SOURCES)[:4],'code':tuple(SOURCES)[4:]}
ORDER=(0,1,5,2,4,3)


def masks(m,mask):
    if not mask or len(mask)%2 or set(mask)-{'0','1'}:
        raise ValueError('Invalid decisions')
    n=len(mask)//2
    fixed={'full':'11'*n,'local':'00'*n,'alternate':'10'*n,'early':'1'*n+'0'*n}
    if ((m in fixed and fixed[m]!=mask) or (m=='budget' and (mask.count('1')!=n or mask[0]!='1'))
            or (m=='threshold' and mask[0]!='1')):
        raise ValueError(f'Incorrect schedule for {m}')


def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def timings(records):
    out={}
    for r in records:
        s,d,m,i,j,t=int(r['seed']),r['doc'],r['mode'],int(r['round']),int(r['position']),float(r['ns_per_byte'])
        k=s,d,m,i
        if (s not in SEEDS or d not in SOURCES or i not in range(6) or j not in range(6)
            or m!=MODES[(i+ORDER[j])%6] or k in out or not math.isfinite(t) or t<=0):
            raise ValueError('Incorrect timing row')
        out[k]=t/1000
    if len(out)!=len(SEEDS)*len(SOURCES)*36:
        raise ValueError('Incomplete timing')
    return out


def diagnostics(raw):
    if len(raw)!=512:
        raise ValueError('Invalid text length')
    distinct=len({raw[i:i+4] for i in range(509)})
    return dict(repeat=1-distinct/509,controls=sum((v<32 and v not in (9,10,13)) or v==127 for v in raw)/512,
                spaces=raw.count(b' ')/512,invalid_utf8=raw.decode(errors='replace').count('\ufffd'))


def outputs(folder):
    out={}
    for r in rows(folder/'generation.csv'):
        s,d,m,i=int(r['seed']),r['doc'],r['mode'],int(r['trial'])
        k=s,d,m,i
        ns=float(r['ns_per_byte'])
        if (s not in SEEDS or d not in SOURCES or m not in MODES or i not in range(4)
            or k in out or not math.isfinite(ns) or ns<=0 or len(r['mask'])!=8):
            raise ValueError('Invalid generation row')
        masks(m,r['mask'])
        raw=(folder/f'{s}_{d}_{m}_{i}.generated').read_bytes()
        out[k]=dict(us=ns/1000,share=r['mask'].count('1')/8,**diagnostics(raw))
    if len(out)!=len(SEEDS)*len(SOURCES)*24:
        raise ValueError('Incomplete generation')
    return out


def scores(folder,s,d):
    loss,share={},{}
    for m in MODES:
        key=folder/f'{s}_{d}_{m}'
        p=np.fromfile(str(key)+'.prob',np.float32).astype(np.float64)
        trace=np.loadtxt(str(key)+'.route',delimiter=',')
        if (p.shape!=(N,) or not np.all((p>0)&(p<=1.00001)) or trace.shape!=(N//B,3)
                or not np.isfinite(trace).all() or not np.isin(trace[:,1],[0,1]).all()
                or not np.array_equal(trace[:,0],np.arange(N//B))):
            raise ValueError('Broken probability or route trace')
        masks(m,''.join(str(int(x)) for x in trace[:,1]))
        share[m]=float(trace[:,1].mean())
        loss[m]=-np.log2(p.reshape(-1,B)).mean(axis=1)
        if m not in ('full','local'):
            off=trace[:,1]==0
            np.testing.assert_array_equal(loss[m][off],loss['local'][off])
            np.testing.assert_array_equal(loss[m][0],loss['full'][0])
    half=N//B//2
    gain=loss['local']-loss['full']
    return dict(loss={m:float(x.mean()) for m,x in loss.items()},share=share,
                gain_first=float(gain[:half].mean()),gain_last=float(gain[half:].mean()))


def summarize(folder):
    meta=json.loads((folder/'run.json').read_text())
    for name,h in meta['frozen'].items():
        if name.endswith(('.txt','.npy','.weights')) and digest(folder/name)!=h:
            raise ValueError('Changed selector inputs')
    for s in SEEDS:
        rule=fit(np.load(folder/f'{s}_fit.npy'))
        np.testing.assert_allclose(rule,np.loadtxt(folder/f'{s}_rule.txt'),rtol=1e-8,atol=1e-9)
    times=timings(rows(folder/'timing.csv'))
    generation=outputs(folder)
    details={(s,d):scores(folder,s,d) for s in SEEDS for d in SOURCES}
    reference=json.loads((folder/'reference.json').read_text())
    result={}
    for group,docs in DOMAINS.items():
        pairs=[(s,d) for d in docs for s in SEEDS]
        bpb={m:mean(details[k]['loss'][m] for k in pairs) for m in MODES}
        advantage=bpb['local']-bpb['full']
        data={}
        for m in MODES:
            paired=[times[s,d,m,i]/times[s,d,'full',i] for s,d in pairs for i in range(6)]
            gen=[generation[s,d,m,i] for s,d in pairs for i in range(4)]
            data[m]=dict(bpb=bpb[m],retained=(bpb['local']-bpb[m])/advantage,
                         median_us=median(times[s,d,m,i] for s,d in pairs for i in range(6)),
                         time_ratio=median(paired),share=mean(details[k]['share'][m] for k in pairs),
                         generation={key:(median if key=='us' else mean)(g[key] for g in gen) for key in gen[0]})
        candidate=data['budget']
        result[group]=dict(modes=data,passes=bool(advantage>0 and candidate['time_ratio']<=.75
             and candidate['retained']>=.70 and bpb['budget']<min(bpb['early'],bpb['alternate'])),
             wins_vs_early=sum(details[k]['loss']['budget']<details[k]['loss']['early'] for k in pairs),
             gain_first=mean(details[k]['gain_first'] for k in pairs),
             gain_last=mean(details[k]['gain_last'] for k in pairs),
             reference={key:mean(reference[d][key] for d in docs) for key in reference[docs[0]]})
    result['files']={f'{s}_{d}':v for (s,d),v in details.items()}
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('--reference',action='store_true',help='Make reference metrics from local source slices')
    args=p.parse_args()
    if args.reference:
        original={d:diagnostics((args.folder/(d+'.sample')).read_bytes()[4097:4609]) for d in SOURCES}
        (args.folder/'reference.json').write_text(json.dumps(original,indent=2)+'\n')
    print(json.dumps(summarize(args.folder),indent=2))
