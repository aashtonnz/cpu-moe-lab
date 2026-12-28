"""Rebuild inputs, verify raw outputs and score all paths with shared fallbacks."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

import numpy as np
from measure import (CAP,MODEL,candidates,dataset,digest,hashfile,jobs,prompts,route,supplied,timed)
from analyze import right

ARMS=('model','first','planner','supplied')
GROUPS=('reading','math','python','calendar')


def decode(path, texts):
    calls={}
    for (i,k),line in zip(jobs(texts),path.read_text().splitlines(),strict=True):
        tag,n,stop,ms,peak,raw,ids,times=line.split('\t')
        assert tag==digest(f'{i}/{k}')[:16] and (i,k) not in calls
        assert stop in ('length','eog','timeout') and 0<int(n)<=1536
        tok=[int(v) for v in ids.split(',') if v]
        ts=[float(v) for v in times.split(',') if v]
        assert len(tok)==len(ts)<=CAP and (len(tok)==CAP)==(stop=='length')
        assert ts==sorted(ts) and all(0<=v<=float(ms) for v in ts)
        assert float(ms)>0 and int(peak)>0
        try:
            text=bytes.fromhex(raw).decode().strip()
        except UnicodeDecodeError:
            text=''
        calls[i,k]=dict(text=text,stop=stop,first=ts[0] if ts else None,ms=float(ms))
    return calls


def path_for(r,arm,plan):
    if arm=='model':
        return None,None,0
    if arm=='supplied':
        answer,cost=timed(supplied,r['op'])
        return ('given' if r['op'] else None),answer,cost
    t=r['text']
    if arm=='first':
        (key,answer),cost=timed(route,t)
    else:
        options,cost=timed(candidates,t)
        if not options:
            assert plan is None
            return None,None,cost
        choice=plan['text'] if plan['stop']=='eog' else ''
        (key,answer),check=timed(route,t,choice)
        cost+=check
    return key,answer,cost


def outcome(r,key,answer,cost,plain,plan):
    cost+=plan['ms'] if plan else 0
    hit=answer is not None
    first=cost if hit else (None if plain['first'] is None else cost+plain['first'])
    elapsed=cost if hit else cost+plain['ms']
    text=answer if hit else plain['text']
    valid=hit or (plain['stop']=='eog' and bool(text))
    ok=valid and right(text,r)
    unsupported=key is not None and r['op'] is None
    mismatch=bool(key in ('M','F','A','P') and candidates(r['text'])[key]!=r['op'])
    return dict(call=key,hit=hit,unsupported=unsupported,mismatch=mismatch,ok=ok,
                wrong=valid and text!='UNKNOWN' and not ok,abstain=valid and text=='UNKNOWN',
                invalid=not valid,first=first,ms=elapsed,text=text,stop='helper' if hit else plain['stop'])


def load(src,folder,record=False):
    meta=json.loads((folder/'meta.json').read_text())
    rows=dataset(src)
    texts=[r['text'] for r in rows]
    assert meta['model']==MODEL and meta['cap']==CAP
    manifest=Path(__file__).with_name('lock.sha256')
    if (folder/'original.sha256').is_file():
        # The archive preserves the pre-run reader. Only its CSV handle cleanup changed.
        prior=folder/'original-cases.py'
        current=manifest.with_name('cases.py')
        original=folder/'original.sha256'
        assert original.read_text().replace(hashfile(prior),hashfile(current))==manifest.read_text()
        manifest=original
    assert meta['lock']==hashfile(manifest)
    assert meta['data']==digest(json.dumps(rows,sort_keys=True))
    assert meta['request']==sha256(prompts(texts)).hexdigest()
    if (folder/'jobs.in').exists():
        assert hashfile(folder/'jobs.in')==meta['request']
    calls=decode(folder/'responses.tsv',texts)
    path=folder/'routing.json'
    stored=[] if record else json.loads(path.read_text())
    if not record:
        assert len(stored)==len(rows)
    for i,r in enumerate(rows):
        plan=calls.get((i,'plan'))
        r['proposal']=None if plan is None else plan['text']
        r['methods']={}
        if record:
            stored.append({})
        for arm in ARMS:
            key,answer,cost=path_for(r,arm,plan)
            if record:
                stored[i][arm]=[key,answer,cost]
            else:
                assert stored[i][arm][:2]==[key,answer]
                cost=stored[i][arm][2]
                assert 0<=cost<1e6
            r['methods'][arm]=outcome(r,key,answer,cost,calls[i,'answer'],plan if arm=='planner' else None)
    if record:
        with path.open('x') as f:
            json.dump(stored,f)
    return rows


def stats(rows,arm):
    vals=[r['methods'][arm] for r in rows]
    assert len(rows)%2==0 and all(a['pair']==b['pair'] for a,b in zip(rows[::2],rows[1::2]))
    flags=[v['ok'] for v in vals]
    pairs=[a and b for a,b in zip(flags[::2],flags[1::2])]
    seconds=sum(v['ms'] for v in vals)/1000
    def med(xs):
        xs=list(xs)
        return round(median(xs),4) if xs else None
    d={k:sum(v[k] for v in vals) for k in ('ok','abstain','invalid','wrong','hit','unsupported','mismatch')}
    d.update(n=len(rows),pairs=sum(pairs),calls=sum(v['call'] is not None for v in vals),
             correct_unknown=sum(v['abstain'] and v['ok'] for v in vals),
             wrong_helper=sum(v['hit'] and not v['ok'] for v in vals),
             seconds=round(seconds,5),per_min=round(sum(flags)*60/seconds,3),
             first_ms=med(v['first'] for v in vals if v['first'] is not None),
             correct_complete_ms=med(v['ms'] for v in vals if v['ok']),
             complete_ms=med(v['ms'] for v in vals))
    return d


def comparison(rows,arm):
    def paired(key):
        x=[r['methods'][key]['ok'] for r in rows]
        return [a and b for a,b in zip(x[::2],x[1::2])]
    delta=np.array(paired(arm),int)-np.array(paired('model'),int)
    rng=np.random.default_rng(8801)
    sample=np.zeros(10000)
    for g in GROUPS:
        group=delta[[r['group']==g for r in rows[::2]]]
        if len(group):
            sample+=rng.choice(group,(len(sample),len(group))).sum(axis=1)
    return dict(gain=int(sum(delta==1)),loss=int(sum(delta==-1)),net=int(delta.sum()),
                interval=np.percentile(sample,[2.5,97.5],method='nearest').tolist())


def summary(rows):
    groups={g:[r for r in rows if r['group']==g] for g in GROUPS}
    other=[r for r in rows if not r['source'].startswith(('independent','second'))]
    groups.update(all=rows,without_reused=other,
                  without_reused_or_calls=[r for r in other if r['group']!='python' or
                                           13<=int(r['pair'][6:])<=20],
                  controls=[r for r in rows if r['group'] in ('calendar','python') and
                            int(r['pair'][len(r['group']):])>20])
    return dict(proposals=dict(Counter(r['proposal'] for r in rows if r['proposal'] is not None)),
        eligible=sum(r['op'] is not None for r in rows),
        groups={g:{a:{**stats(sub,a),**comparison(sub,a)} for a in ARMS} for g,sub in groups.items()})


if __name__=='__main__':
    data=load(Path(sys.argv[1]),Path(sys.argv[2]),'--record' in sys.argv)
    print(json.dumps(summary(data),indent=2,ensure_ascii=False))
