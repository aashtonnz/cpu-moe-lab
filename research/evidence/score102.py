"""Replay both forms of memory, recompute every route and report paired costs."""
import json
import math
import os
import statistics
import subprocess
from collections import Counter
from pathlib import Path
import hashlib
import sys
from data102 import sessions,normal,STEPS
from engine102 import sent,prompt,gate,MODELS,ROOT,sha
from run102 import ARMS,BASE,jobs


def audit_tokens(models,release):
    weights=models/MODELS['q'][2]
    assert sha(weights)==MODELS['q'][3]
    texts=[prompt(t['doc'],t['question']) for s in sessions() for t in s['turns']]
    sep=b'<|endoftext|>'
    assert all(sep not in p for p in texts)
    raw=subprocess.check_output([release/'llama-tokenize','-m',weights,'--ids','--no-bos',
        '--stdin','--no-escape','--log-disable'],input=sep.join(texts),
        env=dict(os.environ,LD_LIBRARY_PATH=str(release)))
    groups=[[]]
    for n in json.loads(raw):
        if n==151643:
            groups.append([])
        else:
            groups[-1].append(n)
    assert len(groups)==len(texts)
    return groups


def check_piece(p,doc):
    if p['span'] is None:
        assert p['answer']=='UNKNOWN'
    else:
        x,y=p['span']
        assert 0<=x<y<=len(doc) and p['answer']==doc[x:y]
    assert p['gap']>=0 and math.isfinite(p['gap']) and 0<p['tokens']<=512


def replay(d):
    ts=sessions()
    meta=json.loads((d/'meta.json').read_text())
    assert meta['base']==BASE and meta['qwen']==list(MODELS['q'])
    assert meta['lock']==sha(ROOT/'lock.sha256') and meta['trace']==sha(d/'trace.jsonl')
    for line in (ROOT/'lock.sha256').read_text().splitlines():
        expected,file=line.split()
        assert sha(ROOT.parents[1]/file)==expected
    groups=json.loads((d/'tokens.json').read_text())
    rows=[json.loads(s) for s in (d/'trace.jsonl').read_text().splitlines()]
    assert len(groups)==40
    assert [(r['i'],r['j'],r['m']) for r in rows]==[(i,j,m) for i,m in jobs() for j in range(5)]
    for r in rows:
        i,j,m=r['i'],r['j'],r['m']
        if j==0:
            previous=[]
            cache={}
        t=ts[i]['turns'][j]
        q,doc=t['question'],t['doc']
        assert r['ns']>0
        if m!='qwen':
            check_piece(r['whole'],doc)
        if m=='select':
            parts=sent(doc)
            cache={k:v for k,v in cache.items() if k[1] in parts}
            assert r['hits']==[(q,s) in cache for s in parts]
            for piece,s in zip(r['local'],parts,strict=True):
                check_piece(piece,s)
                if (q,s) in cache:
                    assert piece==cache[q,s]
                cache[q,s]=piece
            assert gate(q,r['whole'],r['local'])==r['reason']
            assert 0<r['check_ns']<=r['ns']
        assert ('call' in r)==(m=='qwen' or (m=='select' and r['reason']!='accept'))
        if 'call' in r:
            a=r['call']
            ids=groups[5*i+j]
            common=next((k for k,(x,y) in enumerate(zip(previous,ids)) if x!=y),min(len(previous),len(ids)))
            assert a['reset']==(not previous)
            assert a['prompt']==hashlib.sha256(prompt(doc,q)).hexdigest()
            assert (a['n'],a['common'],a['kept'])==(len(ids),common,min(common,len(ids)-1)//32*32)
            assert a['stop'] in ('eog','length') and len(a['ids'])==len(a['arrivals'])<=24
            assert sorted(a['arrivals'])==a['arrivals'] and max(a['arrivals'],default=0)<=a['internal_ms']
            assert a['internal_ms']<=(r['ns']-r.get('check_ns',0))/1e6+.01
            assert r['answer']==bytes.fromhex(a['hex']).decode(errors='replace').strip()
            previous=ids
        else:
            assert r['answer']==r['whole']['answer']
        r['step']=t['step']
        r['ms']=r['ns']/1e6
        r['pass']=r.get('call',{}).get('stop','eog')=='eog' and normal(r['answer']) in set(map(normal,t['answers']))
        r['stale']=j>=3 and normal(r['answer']) in {normal(a) for turn in ts[i]['turns'][2:j] for a in turn['answers']}
    return ts,rows


def stats(rows):
    times=sorted(r['ms'] for r in rows)
    calls=[r['call'] for r in rows if 'call' in r]
    return dict(n=len(rows),passed=sum(r['pass'] for r in rows),stale=sum(r['stale'] for r in rows),
                seconds=round(sum(r['ns'] for r in rows)/1e9,6),median_ms=round(statistics.median(times),3),
                p90_ms=round(times[math.ceil(.90*len(rows))-1],3),max_ms=round(times[-1],3),
                calls=len(calls),prompt=sum(a['n'] for a in calls),kept=sum(a['kept'] for a in calls),
                caps=sum(a['stop']=='length' for a in calls),checks_s=round(sum(r.get('check_ns',0) for r in rows)/1e9,6),
                hits=sum(sum(r.get('hits',[])) for r in rows),pieces=sum(len(r.get('hits',[])) for r in rows))


def score(d):
    ts,rows=replay(d)
    groups={}
    for m in ARMS:
        rs=[r for r in rows if r['m']==m]
        g=groups[m]={'all':stats(rs)}
        for x in STEPS:
            g[x]=stats([r for r in rs if r['step']==x])
        g['sessions']=[stats([r for r in rs if r['i']==i]) for i in range(8)]
        g['perfect']=sum(s['passed']==5 for s in g['sessions'])
        g['chains']=sum(all(r['pass'] for r in rs if r['i']==i and r['j']>=2) for i in range(8))
    idx={(r['m'],r['i'],r['j']):r for r in rows}
    s=groups['select']
    q=groups['qwen']['all']
    f=groups['fast']['all']
    pairs=[]
    for i in range(8):
        for j in range(5):
            a,b,c=[idx[m,i,j] for m in ARMS]
            pairs.append(dict(i=i,j=j,reason=c['reason'],fast=a['pass'],qwen=b['pass'],live=c['pass'],
                              extract_same=a['whole']['answer']==c['whole']['answer'],
                              ids_same=c['call']['ids']==b['call']['ids'] if 'call' in c else None,
                              output_same=normal(c['answer'])==normal(b['answer'])))
    accepted=[p for p in pairs if p['reason']=='accept']
    reason={}
    for k in sorted(set(p['reason'] for p in pairs)):
        part=[p for p in pairs if p['reason']==k]
        reason[k]=dict(n=len(part),fast=sum(p['fast'] for p in part),qwen=sum(p['qwen'] for p in part),
                       live=sum(p['live'] for p in part))
    a=s['all']
    comparison=dict(accepted=len(accepted),wrong_accept=sum(not p['live'] for p in accepted),
                    gained=sum(p['live'] and not p['qwen'] for p in pairs),
                    lost=sum(not p['live'] and p['qwen'] for p in pairs),
                    calls_changed=sum(p['ids_same'] is False for p in pairs),
                    extractions_changed=sum(not p['extract_same'] for p in pairs),
                    disagreements=sum(not p['output_same'] for p in pairs))
    gates=dict(direct=a['passed']>=q['passed']-1,fast=a['passed']>=f['passed']+2,
               updates=s['changed']['passed']>=7,missing=s['withheld']['passed']>=7,
               time=a['seconds']<=q['seconds']*.7,tail=a['p90_ms']<=q['p90_ms']*1.15,
               errors=comparison['wrong_accept']<=1)
    return dict(groups=groups,comparison=comparison,reasons=reason,gates=gates,pairs=pairs,rows=rows)


if __name__=='__main__':
    args=list(map(Path,sys.argv[1:]))
    if len(args)==2:
        print(json.dumps(audit_tokens(*args),separators=(',',':')))
    else:
        print(json.dumps(score(args[0]),ensure_ascii=False,separators=(',',':')))
