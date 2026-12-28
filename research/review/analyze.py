"""Grade the actual model calls and replay the tools-first alternatives."""
from collections import Counter
from decimal import Decimal
import json
from pathlib import Path
import re
from statistics import median
import sys

from compare import (CAP,MODELS,build,digest,inputs,order,prepare)
from hashlib import sha256

ARMS=('small','direct','random','near','memory','local','tools','combined')
GROUPS=('reading','math','python','calendar')
PAIRS=(('direct','small'),('near','direct'),('near','random'),('tools','direct'),
       ('combined','tools'),('combined','direct'),('local','memory'))


def right(answer,case):
    if not answer:
        return False
    answer=answer.strip()
    if case['group']!='math':
        return answer in case['answers']
    def number(s):
        return bool(re.fullmatch(r'[+-]?(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?',s))
    goal=case['answers'][0]
    assert number(goal)
    return number(answer) and Decimal(answer.replace(',',''))==Decimal(goal.replace(',',''))


def read_outputs(path,key,tests):
    sequence=[(-1,'warm'),*order(key,len(tests))]
    log={}
    for (i,name),line in zip(sequence,path.read_text().splitlines(),strict=True):
        tag,n,stop,ms,peak,raw,ids,times=line.split('\t')
        assert tag==digest(f'{i}/{name}')[:16] and stop in ('length','eog','timeout')
        tokens=[int(v) for v in ids.split(',') if v]
        ts=[float(v) for v in times.split(',') if v]
        assert len(tokens)==len(ts)<=CAP and (len(tokens)==CAP)==(stop=='length')
        assert ts==sorted(ts) and all(0<=v<=float(ms) for v in ts)
        assert 1<=int(n)<=1536 and float(ms)>0
        if i<0:
            continue
        try:
            text=bytes.fromhex(raw).decode()
        except UnicodeDecodeError:
            text=None
        log[i,'small' if key=='lfm07' else name]=dict(text=text,stop=stop,ms=float(ms),
             first=ts[0] if ts else None,native=len(tokens),prompt=int(n),rss=int(peak))
    return log


def outcomes(source,folder):
    support,tests=build(source)
    queries=[x['turns'] for x in tests]
    meta=json.loads((folder/'meta.json').read_text())
    rows=meta['records']
    check,_=prepare(support,queries)
    for x,y in zip(check,rows,strict=True):
        assert all(x[k]==y[k] for k in ('tool','transfer','hit','control'))
    calls={}
    for key,entry in meta['models'].items():
        assert all(entry[k]==v for k,v in MODELS[key].items())
        expected=inputs(key,support,queries,rows)
        assert sha256(expected).hexdigest()==entry['input_hash']
        path=folder/(key+'.in')
        if path.exists():
            assert path.read_bytes()==expected
        calls.update(read_outputs(folder/(key+'.tsv'),key,tests))
    assert len(calls)==4*len(tests)
    update=sum(meta['updates_ms'])/len(tests)
    results=[]
    for i,(case,r) in enumerate(zip(tests,rows,strict=True)):
        record=dict(group=case['group'],key=case['key'],pair=case['pair'],missing=case['answers']==['UNKNOWN'],
                    tool=r['tool'] is not None,same_example=r['hit']==r['control'],methods={})
        for arm in ARMS:
            use_tools=arm in ('tools','combined','local')
            use_memory=arm in ('near','random','combined','memory','local')
            hit=use_tools and r['tool'] is not None
            cost=(r['tool_ms'] if use_tools else 0)+(update if use_memory else 0)
            if use_memory and not hit:
                cost+=r['random_ms'] if arm=='random' else r['lookup_ms']
            if hit:
                v=dict(text=r['tool'],ms=cost,stop='tool')
            elif arm in ('memory','local'):
                v=dict(text=r['transfer'],ms=cost+r['transfer_ms'],stop='reuse' if r['transfer'] else 'abstain')
            else:
                key={'tools':'direct','combined':'near'}.get(arm,arm)
                v=calls[i,key].copy()
                v['ms']+=cost
            v['correct']=v['stop'] in ('eog','tool','reuse') and right(v['text'],case)
            record['methods'][arm]=v
        results.append(record)
    return results


def summarize(rows):
    out={}
    for arm in ARMS:
        values=[r['methods'][arm] for r in rows]
        total=sum(v['ms'] for v in values)
        n=sum(v['correct'] for v in values)
        groups=Counter(r['group'] for r in rows if r['methods'][arm]['correct'])
        pairs={r['pair'] for r in rows if r['group']=='calendar'}
        assert len(pairs)==12
        solved=sum(all(r['methods'][arm]['correct'] for r in rows if r['pair']==pair) for pair in pairs)
        reading=[sum(r['methods'][arm]['correct'] for r in rows if r['group']=='reading'
                      and r['missing']==flag) for flag in (False,True)]
        out[arm]=dict(correct=n,by_group=[groups[g] for g in GROUPS],reading=reading,
                      calendar_pairs=solved,seconds=round(total/1000,4),
                      median_ms=round(median(v['ms'] for v in values),4),
                      per_min=round(60000*n/total,3),stops=dict(Counter(v['stop'] for v in values)),
                      peak_model_kib=max((v.get('rss',0) for v in values),default=0),
                      prompt_tokens=sum(v.get('prompt',0) for v in values),
                      output_tokens=sum(v.get('native',0) for v in values))
    pairs={}
    for a,b in PAIRS:
        counts=Counter()
        for row in rows:
            x,y=[row['methods'][k]['correct'] for k in (a,b)]
            counts['both' if x and y else 'won' if x else 'lost' if y else 'neither']+=1
        pairs[a+'-'+b]={k:counts[k] for k in ('won','lost','both','neither')}
    return dict(methods=out,pairs=pairs,
                same_example=sum(r['same_example'] for r in rows),
                tool_hits=dict(Counter(r['group'] for r in rows if r['tool'])),
                tool_errors=sum(r['tool'] and not r['methods']['tools']['correct'] for r in rows))


def review(source,root):
    rows=outcomes(source,root/'quality')
    results=summarize(rows)
    results['speed']={}
    for name in ('LFM2-700M','LFM2.5-1.2B-Instruct'):
        items=json.loads((root/(name+'.json')).read_text())
        assert [v['n_depth'] for v in items]==[1024,4096]
        for v in items:
            assert v['n_threads']==4 and v['n_gpu_layers']==0 and len(v['samples_ns'])==3
            assert v['n_gen']==128 and v['n_prompt']==0 and v['build_number']==8180
            assert all(abs(t-128e9/ns)<.001 for t,ns in zip(v['samples_ts'],v['samples_ns'],strict=True))
        results['speed'][name]=[v['avg_ts'] for v in items]
    return rows,results


if __name__=='__main__':
    root=Path(sys.argv[2])
    rows,results=review(Path(sys.argv[1]),root)
    (root/'decisions.json').write_text(json.dumps(rows,indent=2)+'\n')
    print(json.dumps(results,indent=2))
