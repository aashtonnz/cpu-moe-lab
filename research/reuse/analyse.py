"""Rebuild all inputs, independently check overlap, and score before aggregation."""
import hashlib
import json
import os
from pathlib import Path
from statistics import median
import subprocess
import sys

from study import CASES,HERE,MODEL,MODES,STEPS,WEIGHTS,jobs,sha,stream


def token_audit(models,release):
    model=models/MODEL
    assert sha(model)==WEIGHTS
    messages=[s for _,m,_,s,r in jobs() if r and m=='whole']
    sep='<|endoftext|>'
    assert all(sep not in s for s in messages)
    ids=json.loads(subprocess.check_output([release/'llama-tokenize','-m',model,'--ids','--no-bos',
        '--stdin','--no-escape','--log-disable'],input=sep.join(messages).encode(),
        env=dict(os.environ,LD_LIBRARY_PATH=str(release))))
    groups=[[]]
    for token in ids:
        if token==151643:
            groups.append([])
        else:
            groups[-1].append(token)
    assert len(groups)==len(messages)
    return groups


def norm(s):
    return s.strip().removesuffix('.').casefold()


def check_answer(r,text,stop):
    complete=text.strip().splitlines()
    value=norm(complete[-1]) if complete else ''
    return dict(ok=stop=='eog' and value==norm(r['answer']),
                stale=value in {norm(s) for s in r['stale']},abstain=value=='unknown')


def load(folder):
    meta=json.loads((folder/'meta.json').read_text())
    assert meta['weights']==WEIGHTS and meta['block']==32 and meta['cap']==24
    assert meta['lock']==sha(HERE/'lock.sha256')
    for line in (HERE/'lock.sha256').read_text().splitlines():
        h,p=line.split()
        assert sha(HERE.parents[1]/p)==h
    assert hashlib.sha256(stream()).hexdigest()==meta['inputs']
    if (folder/'requests.in').exists():
        assert sha(folder/'requests.in')==meta['inputs']
    tokens=iter(json.loads((folder/'tokens.json').read_text()))
    prompts={r['text']:next(tokens) for _,mode,_,_,r in jobs() if r and mode=='whole'}
    assert next(tokens,None) is None and len(prompts)==30
    prev=[]
    rows={}
    for job,line in zip(jobs(),(folder/'trace.tsv').read_text().splitlines(),strict=True):
        k,m,reset,msg,r=job
        tag,mode,n,prefix,kept,stop,ms,peak,hextext,ids,ts=line.split('\t')
        assert k==tag and mode==m
        if r is None:
            continue
        if reset:
            prev=[]
        toks=prompts[r['text']]
        limit=min(len(toks),len(prev))
        shared=next((i for i in range(limit) if toks[i]!=prev[i]),limit)
        prev=toks
        assert int(n)==len(toks) and 0<len(toks)<=256 and int(prefix)==shared
        expected=min(shared,len(toks)-1)//32*32 if mode=='reuse' else 0
        assert int(kept)==expected and float(ms)>0 and int(peak)>0
        text=bytes.fromhex(hextext).decode(errors='replace')
        gen=[int(t) for t in ids.split(',') if t]
        times=[float(t) for t in ts.split(',') if t]
        assert stop in ('eog','length') and (len(gen)==24)==(stop=='length')
        assert len(gen)==len(times)<=24 and times==sorted(times) and all(0<=x<=float(ms) for x in times)
        entry=rows.setdefault(r['text'],dict(**r,prompt=int(n),common=shared,arms={}))
        assert mode not in entry['arms']
        entry['arms'][mode]=dict(**check_answer(r,text,stop),ms=float(ms),kept=expected,stop=stop,
            first=times[0] if times else None,text=text,ids=gen,peak_kib=int(peak))
    assert len(rows)==30 and all(set(r['arms'])==set(MODES) for r in rows.values())
    return list(rows.values())


def same(r,a,b):
    return all(r['arms'][a][k]==r['arms'][b][k] for k in ('ids','text','stop'))


def stats(rows):
    out={}
    for m in MODES:
        vals=[r['arms'][m] for r in rows]
        elapsed=sum(v['ms'] for v in vals)
        first=[v['first'] for v in vals if v['first'] is not None]
        out[m]=dict(n=len(vals),ok=sum(v['ok'] for v in vals),stale=sum(v['stale'] for v in vals),
                    unknown=sum(v['abstain'] for v in vals),cut=sum(v['stop']=='length' for v in vals),
                    input_tokens=sum(r['prompt'] for r in rows),reused=sum(v['kept'] for v in vals),
                    generated=sum(len(v['ids']) for v in vals),seconds=round(elapsed/1000,5),
                    first_seconds=round(sum(first)/1000,5),median_first_ms=round(median(first),3) if first else None,
                    peak_kib=max(v['peak_kib'] for v in vals))
    for m in ('whole','split'):
        out[m]['identical_to_reuse']=sum(same(r,m,'reuse') for r in rows)
        out[m]['saved_percent']=round(100*(1-out['reuse']['seconds']/out[m]['seconds']),2)
        out[m]['new_stale']=sum(r['arms']['reuse']['stale'] and not r['arms'][m]['stale'] for r in rows)
    return out


def summary(rows):
    all_rows=stats(rows)
    by_name={name:stats([r for r in rows if r['name']==name]) for name,*_ in CASES}
    by_step={step:stats([r for r in rows if r['step']==step]) for step in STEPS}
    whole,split,reuse=(all_rows[m] for m in MODES)
    gate=dict(time=whole['saved_percent']>=20,answers=reuse['ok']>=whole['ok'],
              stale=whole['new_stale']==0,integrity=split['identical_to_reuse']==len(rows))
    return dict(overall=all_rows,steps=by_step,sessions=by_name,checks=gate,passed=all(gate.values()),
                split_whole_equal=sum(same(r,'split','whole') for r in rows),
                faster_sessions=sum(v['whole']['saved_percent']>0 for v in by_name.values()))


if __name__=='__main__':
    if len(sys.argv)==3:
        out=token_audit(*map(Path,sys.argv[1:]))
    else:
        out=summary(load(Path(sys.argv[1])))
    print(json.dumps(out,indent=2))
