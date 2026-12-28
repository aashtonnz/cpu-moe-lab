"""Read unobserved/observed greedy paths and cost a fixed-prefix early-exit replay."""
from collections import defaultdict,Counter
import json
import math
from pathlib import Path
from statistics import median,mean
import sys
from tokenizers import Tokenizer
from launch95 import ROOT,cases,jobs,stream,sha,SHA

TOKENIZER='aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4'
DEPTH=36
CHECKS=(12,18,24,30)
GAPS=(0,2,5,10)
GROUPS=('all','prose','code','reason')


def generation(path):
    runs=defaultdict(list)
    for line in path.read_text().splitlines():
        i,j,n,t,z,stop,ms,peak,raw=line.split('\t')
        i=int(i)
        assert len(runs[i])==int(j)<49 and 0<int(n)<=256
        assert not runs[i] or not runs[i][-1]['stop']
        assert (stop=='1')==(not raw) and stop in ('0','1')
        assert 0<float(ms)<math.inf and 0<=int(t)<151936 and math.isfinite(float(z))
        runs[i].append(dict(i=i,j=int(j),n=int(n),t=int(t),z=float(z),stop=bool(int(stop)),
                            ms=float(ms),peak=int(peak),piece=bytes.fromhex(raw)))
    assert list(runs)==[i for i,q in jobs()]
    del runs[-1]
    for r in runs.values():
        assert len(r)>1 and (len(r)==49 or r[-1]['stop'])
        assert len({x['n'] for x in r})==1
    return dict(runs)


def visible(r,tok):
    raw=b''.join(x['piece'] for x in r)
    text=raw.decode()
    ids=tok.encode(text,add_special_tokens=False).ids
    assert tok.decode(ids,skip_special_tokens=False)==text
    assert tok.decode([x['t'] for x in r if not x['stop']],skip_special_tokens=False)==text
    assert ids and tok.decode([ids[0]],skip_special_tokens=False).encode()==r[0]['piece']
    return text,len(ids)


def probes(path):
    values=[]
    for row in path.read_text().splitlines():
        step,d,t,best,runner,gap,ms=row.split('\t')
        if int(d)==1: values.append([])
        sub=values[-1]
        assert int(step)==len(values)-1 and int(d)==len(sub)+1<=DEPTH
        assert int(t)!=int(runner) and all(0<=int(x)<151936 for x in (t,runner))
        assert math.isfinite(float(best)) and 0<=float(gap)<math.inf and 0<float(ms)<math.inf
        sub.append(dict(t=int(t),z=float(best),gap=float(gap),runner=int(runner),ms=float(ms)))
    assert all(len(v)==DEPTH for v in values)
    return values


def bounds(hits):
    assert hits and hits[-1]
    first=hits.index(True)+1
    stable=max([j+2 for j,hit in enumerate(hits) if not hit]+[1])
    return first,stable


def load(d,tokenizer):
    assert sha(tokenizer)==TOKENIZER
    tok=Tokenizer.from_file(str(tokenizer))
    meta=json.loads((d/'meta.json').read_text())
    assert meta['weights']==SHA and sha(ROOT/'lock.sha256')==meta['lock']
    assert (d/'input.tsv').read_text()==stream() and meta['inputs']==sha(d/'input.tsv')
    for k in ('base','trace','shallow','probe'): assert sha(d/(k+'.tsv'))==meta[k+'_sha']
    full,traced,cut=[generation(d/(k+'.tsv')) for k in ('base','trace','shallow')]
    scores=probes(d/'probe.tsv')
    index=0
    details=[]
    for i,base in full.items():
        assert len(traced[i])==len(base)
        for x,y in zip(base,traced[i],strict=True):
            assert (x['t'],x['piece'],x['stop'],x['n'])==(y['t'],y['piece'],y['stop'],y['n'])
            p=scores[index]
            assert p[-1]['t']==x['t']
            hits=[z['t']==x['t'] for z in p]
            first,stable=bounds(hits)
            x.update(p=p,hits=hits,first=first,stable=stable,
                     trace_error=abs(x['z']-y['z']),error=abs(p[-1]['z']-y['z']))
            index+=1
        short=cut[i]
        same=0
        for x,y in zip(base,short):
            # The two model histories are still identical up to this decision.
            if x['t']!=y['t']: break
            same+=1
        a,n=visible(base,tok)
        b,m=visible(short,tok)
        g,name,q=cases()[i]
        details.append(dict(i=i,group=g,name=name,q=q,full=a,shallow=b,
                     matched=same,identical=same==len(base)==len(short),
                     full_count=n,cut_count=m,full_stop=base[-1]['stop'],cut_stop=short[-1]['stop'],
                     full_ms=sum(x['ms'] for x in base[1:]),cut_ms=sum(x['ms'] for x in short[1:]),
                     prefix_tests=min(same+1,len(base),len(short)),
                     prefix_disagree=sum(x['p'][23]['t']!=y['t'] for x,y in
                                         zip(base[:same+1],short[:same+1]))))
    assert index==len(scores)
    return full,cut,sorted(details,key=lambda r:r['i'])


def speed(runs,ids,n):
    steps=[x for i in ids for x in runs[i]]
    ms=sum(x['ms'] for x in steps if x['j'])
    first=sum(x['ms'] for x in steps if not x['j'])
    return dict(choices=len(steps),visible=n,post_first_visible=n-len(ids),
                decode_ms=round(ms,4),first_ms=round(first,4),
                all_s=round((first+ms)/1000,4),rate=round((n-len(ids))*1000/ms,3),
                per_step=round(ms/(len(steps)-len(ids)),4),overall=round(n*1000/(first+ms),3),
                median_first_ms=round(median(runs[i][0]['ms'] for i in ids),3),
                stopped=sum(runs[i][-1]['stop'] for i in ids))


def select(p,checks,threshold):
    for j,k in enumerate(checks):
        if p[k-1]['gap']>=threshold:
            return k,j+1
    return DEPTH,len(checks)+1


def policy(steps,checks,threshold,block,head,baseline):
    exits=Counter()
    first_miss={}
    checks_paid=0
    errors=0
    for s in steps:
        k,count=select(s['p'],checks,threshold)
        exits[k]+=1
        checks_paid+=count
        if not s['hits'][k-1]:
            errors+=1
            first_miss.setdefault(str(s['i']),s['j']+1)
    ms=sum(k*n for k,n in exits.items())*block+checks_paid*head
    saved=100*(1-ms/baseline)
    return dict(checkpoints=checks,gap=threshold,errors=errors,agreement=round(100*(1-errors/len(steps)),4),
                preserved=len({s['i'] for s in steps})-len(first_miss),first_error=first_miss,
                exits={str(k):v for k,v in sorted(exits.items())},checks=checks_paid,saved_pct=round(saved,4),
                passes=(errors/len(steps)<=.01 and len(first_miss)<=2 and saved>=25))


def summary(full,cut,details):
    allsteps=[x for r in full.values() for x in r]
    after=[x for x in allsteps if x['j']]
    times=[v['ms'] for x in after for v in x['p']]
    head=median(times)
    results={}
    for g in GROUPS:
        rows=[r for r in details if g=='all' or r['group']==g]
        ids=[r['i'] for r in rows]
        steps=[x for x in after if x['i'] in ids]
        base=speed(full,ids,sum(r['full_count'] for r in rows))
        reduced=speed(cut,ids,sum(r['cut_count'] for r in rows))
        baseline=sum(x['ms'] for x in steps)
        block=(baseline/len(steps)-head)/DEPTH
        assert block>0
        ratio=mean(x['first'] for x in steps)/DEPTH
        with_head=ratio*block*DEPTH+head
        final=base['post_first_visible']
        layers=[]
        for j in range(DEPTH):
            layers.append(dict(layer=j+1,agree=sum(x['hits'][j] for x in steps),
                               first=sum(x['first']==j+1 for x in steps),
                               stable=sum(x['stable']==j+1 for x in steps),
                               reversed=sum(x['hits'][j] and x['stable']>j+1 for x in steps)))
        results[g]=dict(base=base,shallow=reduced,steps=len(steps),n=len(rows),
                avg_first=round(ratio*DEPTH,4),median_first=median(x['first'] for x in steps),
                avg_stable=round(mean(x['stable'] for x in steps),4),median_stable=median(x['stable'] for x in steps),
                reversals=sum(x['first']<x['stable'] for x in steps),
                no_early=sum(x['first']==DEPTH for x in steps),
                optimistic_gain=round(1/ratio,4),optimistic_rate=round(final*1000/(baseline*ratio),3),
                one_head_rate=round(final*1000/(len(steps)*with_head),3),
                block_ms=round(block,5),layers=layers,identical=sum(r['identical'] for r in rows),
                prefix_median=median(r['matched'] for r in rows),prefix_disagree=sum(r['prefix_disagree'] for r in rows),
                prefix_tests=sum(r['prefix_tests'] for r in rows))
        if g=='all':
            policies=[policy(steps,[k],gap,block,head,baseline) for k in CHECKS for gap in GAPS]
            policies.append(policy(steps,list(CHECKS),5,block,head,baseline))
    a=results['all']
    return dict(groups=results,head_ms=round(head,5),head_calls=len(times),head_time_s=round(sum(times)/1000,3),
                max_callback_delta=max(x['trace_error'] for x in allsteps),
                max_head_delta=max(x['error'] for x in allsteps),projections=len(allsteps)*DEPTH,
                policies=policies,details=details,
                advance=(a['optimistic_gain']>=2 and a['optimistic_rate']>=100 and any(p['passes'] for p in policies)))


if __name__=='__main__':
    print(json.dumps(summary(*load(*map(Path,sys.argv[1:]))),indent=2,ensure_ascii=False))
