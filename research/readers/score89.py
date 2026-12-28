"""Verify all inputs, join traces and score the two readers behind identical decisions."""
import json
import sys
from hashlib import sha256
from pathlib import Path
from statistics import median
import numpy as np

from run89 import CAP,HERE,READERS,decide,digest,hashfile,inputs,jobs,make
from grade89 import grade,final

BASE='lfm-short'
ARMS=(BASE,'qwen-short','lfm-room','qwen-room')
MIX=('compact','long')
GROUPS=('passage','notice','math','operation')


def read_trace(path,key,indices):
    model,style=key.split('-')
    responses={}
    for i,line in zip(indices,path.read_text().splitlines(),strict=True):
        tag,n,stop,ms,peak,raw,ids,times=line.split('\t')
        assert tag==digest(f'{model}/{style}/{i}')[:16] and i not in responses
        assert 0<int(n)<=1536 and int(peak)>0 and float(ms)>0
        assert stop in ('eog','length','timeout')
        tokens=[int(v) for v in ids.split(',') if v]
        ts=[float(v) for v in times.split(',') if v]
        assert len(tokens)==len(ts)<=CAP[style] and (stop=='length')==(len(tokens)==CAP[style])
        assert ts==sorted(ts) and all(0<=v<=float(ms) for v in ts)
        try:
            text=bytes.fromhex(raw).decode().strip()
        except UnicodeDecodeError:
            text=''
        responses[i]=dict(text=text,ms=float(ms),stop=stop,first=ts[0] if ts else None,
                          prompt=int(n),tokens=len(ts),peak=int(peak))
    return responses


def selection(name,text):
    if name in MIX:
        return 'qwen-short' if (len(text)<=200)==(name=='compact') else BASE
    return name


def outcome(row,decision,call):
    hit=decision['value'] is not None
    cost=decision['ms']
    if hit:
        call=dict(text=decision['value'],stop='helper',op=decision['op'],ms=0,first=0,
                  prompt=0,tokens=0,peak=0)
    res=grade(row,call,hit)
    return dict(**res,helper=hit,ms=call['ms']+cost,stop=call['stop'],text=call['text'],
                first=None if call['first'] is None else call['first']+cost,
                prompt=call['prompt'],tokens=call['tokens'],peak=call['peak'],
                strict=res['op_ok'] and call['stop'] in ('eog','helper') and call['text'] in row['answers'])


def load(src,folder):
    meta=json.loads((folder/'meta.json').read_text())
    assert meta['readers']==READERS and meta['caps']==CAP
    assert meta['lock']==hashfile(HERE/'lock.sha256')
    for line in (HERE/'lock.sha256').read_text().splitlines():
        h,p=line.split()
        assert hashfile(HERE.parents[1]/p)==h,p
    rows=make(src)
    assert digest(json.dumps(rows,sort_keys=True))==meta['data']
    texts=[r['text'] for r in rows]
    ds=meta['helpers']
    for t,d in zip(texts,ds,strict=True):
        assert {k:v for k,v in d.items() if k!='ms'}==decide(t)
        assert 0<=d['ms']<1000
    indices=jobs(texts,ds)
    assert len(indices)==57 and len(set(indices))==57
    traces={}
    for a in ARMS:
        key=sha256(inputs(*a.split('-'),texts,ds)).hexdigest()
        assert key==meta['inputs'][a]
        stream=folder/(a+'.in')
        if stream.exists():
            assert hashfile(stream)==key
        traces[a]=read_trace(folder/(a+'.tsv'),a,indices)
    for i,(r,d) in enumerate(zip(rows,ds)):
        r['methods']={}
        r['shadow']={}
        r['helper_ms']=d['ms']
        for a in ARMS+MIX:
            method=selection(a,r['text'])
            call=traces[method].get(i)
            r['methods'][a]=outcome(r,d,call)
            if i>=len(rows)-8 and a in ARMS:
                r['shadow'][a]=outcome(r,dict(value=None,ms=0),call)
    return rows


def pairs(rows,a,view='methods',metric='ok'):
    values=[r[view][a][metric] for r in rows]
    assert len(rows)%2==0
    assert all(u['pair']==v['pair'] for u,v in zip(rows[::2],rows[1::2]))
    return np.array([x and y for x,y in zip(values[::2],values[1::2])],int)


def change(rows,a,b=BASE):
    delta=pairs(rows,a)-pairs(rows,b)
    rng=np.random.default_rng(891)
    samples=np.zeros(10000)
    for g in GROUPS:
        grp=delta[[r['group']==g for r in rows[::2]]]
        if len(grp):
            samples+=rng.choice(grp,(len(samples),len(grp))).sum(axis=1)
    return dict(gain=int(sum(delta>0)),loss=int(sum(delta<0)),net=int(delta.sum()),
                interval=np.percentile(samples,[2.5,97.5],method='nearest').tolist())


def stats(rows,a,view='methods'):
    vals=[r[view][a] for r in rows]
    total=sum(v['ms'] for v in vals)/1000
    d={k:sum(v[k] for v in vals) for k in
       ('ok','wrong','unknown','unnecessary','invalid','unsupported','answer_ok','strict','helper','prompt','tokens')}
    p=int(pairs(rows,a,view).sum())
    def med(xs):
        xs=list(xs)
        return round(median(xs),4) if xs else None
    d.update(n=len(rows),pairs=p,seconds=round(total,5),correct_min=round(d['ok']*60/total,3),
        pairs_min=round(p*60/total,3),median_ms=med(v['ms'] for v in vals),
        first_ms=med(v['first'] for v in vals if v['first'] is not None),
        peak_kib=max(v['peak'] for v in vals),strict_pairs=int(pairs(rows,a,view,'strict').sum()),
        wrong_op=sum(not v['op_ok'] for v in vals),
        missing=sum(r['answers']==['UNKNOWN'] for r in rows),
        correct_unknown=sum(v['ok'] and v['unknown'] for v in vals),
        correct_given=sum(v['ok'] and not v['unknown'] for v in vals))
    assert d['ok']+d['wrong']+d['unnecessary']+d['invalid']==len(rows)
    return d


def summary(rows):
    groups={g:[r for r in rows if r['group']==g] for g in GROUPS}
    groups['fallback']=[r for r in rows if not r['methods'][BASE]['helper']]
    groups['all']=rows
    assert len(groups['fallback'])==48 and len(groups['all'])==72
    table={g:{a:stats(sub,a) for a in ARMS+MIX} for g,sub in groups.items()}
    comparisons={}
    for a in ARMS[1:]+MIX:
        old,new=table['all'][BASE],table['all'][a]
        net=change(groups['fallback'],a)
        gates=dict(pairs=net['net']>=3,groups=all(table[g][a]['pairs']>=table[g][BASE]['pairs']
                   for g in GROUPS[:-1]),wrong=new['wrong']<=old['wrong'],rate=new['correct_min']>=old['correct_min'])
        delta=new['ok']-old['ok']
        comparisons[a]=dict(**net,criteria=gates,passed=all(gates.values()),
            extra_seconds_per_gain=round((new['seconds']-old['seconds'])/delta,3) if delta>0 else None)
    return dict(groups=table,comparison=comparisons,
                longer={m:change(groups['fallback'],m+'-room',m+'-short') for m in READERS},
                shadow={a:stats(rows[-8:],a,'shadow') for a in ARMS},
                scope_main=stats(rows[-8:],BASE),helper_ms=round(sum(r['helper_ms'] for r in rows),5))


if __name__=='__main__':
    print(json.dumps(summary(load(*map(Path,sys.argv[1:]))),indent=2))
