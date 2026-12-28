import json
import platform
import random
import sys
from time import perf_counter
from decode97 import Path,backend,run,sha,EXE,ROOT,POLICY,prompt
from convert97 import MODELS
import csv


def tasks():
    with (ROOT/'tasks.tsv').open() as f:
        return list(csv.DictReader(f,delimiter='\t'))


def question(c,var):
    return ' '.join([c['record'],c[var],c['request']])


def jobs():
    order=[(i,v) for i in range(6) for v in 'ab']
    rng=random.Random(9701)
    rng.shuffle(order)
    for m in MODELS:
        for i,v in order:
            methods=[k for k in POLICY if (m=='serial')==(k=='serial')]
            rng.shuffle(methods)
            for method in methods:
                yield m,i,v,method


def main(d,out):
    out.mkdir(exist_ok=True,parents=True)
    checks={}
    for name in MODELS:
        r=json.loads((out/(name+'-validation.json')).read_text())
        row=r['rows'][r['first']]
        assert row['reference']==row['runner'] and r['matched']>=.8*r['checked']
        assert r['mean_abs_probability_gap']<.06 and 'ottawa' in r['reply'].lower()
        assert sha(d/(name+'.json'))==MODELS[name][-1]
        checks[name]=sha(d/(name+'.gguf'))
    meta=dict(base='573813ec6227fdd222457db122b9baa0dbe216d5',python=platform.python_version(),
              platform=platform.platform(),binary=sha(EXE),manifest=sha(ROOT/'lock.sha256'),
              weights=checks,sources=MODELS,loading_and_warmup_ms={})
    dest=out/'trace.jsonl'
    with dest.open('x') as f:
        for m in MODELS:
            start=perf_counter()
            with backend(d,m,out/(m+'.log')) as (tok,step):
                run(tok,step,'Write a very short message wishing a colleague good luck on a job interview tomorrow.',
                    'careful' if m=='block' else 'serial')
                meta['loading_and_warmup_ms'][m]=1000*(perf_counter()-start)
                for model,i,v,method in jobs():
                    if model!=m:
                        continue
                    q=question(tasks()[i],v)
                    result=run(tok,step,q,method)
                    result.update(i=i,v=v,method=method)
                    print(json.dumps(result,separators=(',',':')),file=f,flush=True)
                    print(i,v,method,len(result['events']),round(result['total']/1000,2),flush=True)
    meta['trace']=sha(dest)
    (out/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
