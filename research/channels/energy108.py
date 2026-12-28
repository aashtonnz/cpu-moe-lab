"""Recount channel energy and actual Q4_0 down blocks touched from CPU traces."""
from audit108 import *


def selection(x,k):
    order=np.argsort(-x,axis=1,kind='stable')
    keep=np.zeros_like(x,dtype=bool)
    np.put_along_axis(keep,order[:,:k],True,axis=1)
    return keep


def measure(data,order,pct):
    samples=[]
    for i,trace in data.items():
        prompt=selection(trace[0],W*pct//100)
        fixed=mask(order,pct).astype(bool)
        for step in sorted(trace):
            if step==0 or step&(step-1):
                continue
            v=trace[step].astype('float64')
            scale=v.sum(1)
            assert (scale>0).all()
            by_group=v.reshape(L,W//G,G).sum(2)
            selectors={
                'fixed':fixed,'prompt':prompt,
                'previous':selection(trace[step-1],W*pct//100),
                'current':selection(v,W*pct//100),
                'aligned':np.repeat(selection(by_group,(W//G)*pct//100),G,axis=1)
            }
            row=dict(i=i,step=step)
            for name,keep in selectors.items():
                assert np.all(keep.sum(axis=1)==W*pct//100)
                fraction=(v*keep).sum(1)/scale
                row[name]=float(fraction.mean())
                if name in ('current','prompt','previous'):
                    row[name+'_blocks']=float(keep.reshape(L,W//G,G).any(axis=2).mean())
            assert all(row['current']+1e-9>=row[name] for name in selectors)
            assert row['aligned']+1e-9>=row['fixed']
            samples.append(row)
    fields=[k for k in samples[0] if k not in ['i','step']]
    ids=sorted(set(r['i'] for r in samples))
    avgs=[dict(i=i,**{k:statistics.mean(r[k] for r in samples if r['i']==i) for k in fields}) for i in ids]
    return dict(positions=len(samples),requests=len(ids),means={k:statistics.mean(r[k] for r in avgs) for k in fields},
                per_request=avgs,observations=samples)


def compute(d,bin_dir):
    info=json.loads((d/'meta.json').read_text())
    rows=records(d)
    paired=json.loads((d/'paired.json').read_text())
    assert paired['original']==info['files']['sample.bin']
    assert paired['pairs']==sha(bin_dir/'pairs.bin')
    for rec in paired['checks']:
        ref=rows['profile',rec['i']]
        assert rec['steps']==ref['steps'] and rec['ids']==[v[0] for v in ref['events']]
    for f in ('energy.bin',):
        assert sha(bin_dir/f)==info['files'][f]
    order,n=rank(bin_dir/'energy.bin')
    fit=json.loads((d/'fit.json').read_text())
    assert fit['order']==order.tolist() and fit['positions']==n and fit['energy']==info['files']['energy.bin']
    for pct in (25,75):
        assert hashlib.sha256(mask(order,pct).tobytes()).hexdigest()==fit['models'][str(pct)]['mask']
    raw=np.fromfile(bin_dir/'pairs.bin',dtype=[('q','<i4'),('j','<i4'),('x','<f4',(L,W))])
    assert np.isfinite(raw['x']).all() and raw['x'].min()>=0
    trace={}
    for rec in raw:
        i,j=int(rec['q']),int(rec['j'])
        assert j not in trace.setdefault(i,{})
        trace[i][j]=rec['x']
    assert sorted(trace)==list(range(len(questions())))
    for i,steps in trace.items():
        n=rows['profile',i]['steps']
        assert sorted(steps)==[j for j in range(n) if j==0 or j&(j-1)==0 or (j+1)&j==0]
    return {str(p):measure(trace,order,p) for p in [25,50,75]}


if __name__=='__main__':
    print(json.dumps(compute(*map(Path,sys.argv[1:])),separators=(',',':')))
