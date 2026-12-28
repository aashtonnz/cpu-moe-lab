"""Validate the runner log and score complete answers and equal-time comparisons."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import mean,median

from metrics import measure
from questions import probes,retrieve,sentences

LIMIT=4000
N=96
MODES=('full','short','direct','early','alternate','adaptive')


def generated(folder,rows):
    with (folder/'answers.tsv').open() as f:
        data=list(csv.reader(f,delimiter='\t',quoting=csv.QUOTE_NONE))
    expected=['warmup']+[f'{i}_{m}' for i in range(len(rows))
                         for m in (('full','short') if i%2==0 else ('short','full'))]
    if [r[0] for r in data]!=expected:raise ValueError('Runner schedule or length')
    result={}
    for key,n,g,stop,cpu,pre,wall,raw,tokens in data:
        n,g,stop=int(n),int(g),int(stop)
        cpu,pre,wall=map(float,(cpu,pre,wall))
        ids=[int(t) for t in tokens.split(',') if t]
        if (not 0<n<=2024 or not 0<=g<=24 or stop not in (0,1) or (stop==0)!=(g==24)
                or len(ids)!=g or any(t<0 for t in ids)
                or not all(math.isfinite(x) and x>0 for x in (cpu,pre,wall)) or pre>wall):
            raise ValueError(f'Invalid generation {key}')
        result[key]=dict(answer=bytes.fromhex(raw).decode(errors='replace'),cpu_ms=cpu,wall_ms=wall,
                         stopped=bool(stop),input_tokens=n,output_tokens=g)
    return result


def validate(rows,direct):
    if (len(rows)!=N+24 or len(direct)!=len(rows) or len({r['id'] for r in rows})!=len(rows)
            or any(r['group']!='natural' for r in rows[:N])):
        raise ValueError('Incomplete sample')
    for r,got in zip(rows,direct,strict=True):
        if (not math.isfinite(got['rank_share_ms']) or got['rank_share_ms']<0
            or got['id']!=r['id'] or got['answer'] not in r['text'] or not got['answer']
            or not math.isfinite(got['confidence'])
            or not all(math.isfinite(v) and v>0 for v in [got['cpu_ms'],got['wall_ms'],r['retrieval_ms']])
            or retrieve(r['text'],r['q'])!=(r['short'],r['idx'])):
            raise ValueError('Extractor or retrieval mismatch')
    for r,p in zip(rows[N:],probes(),strict=True):
        if any(r[k]!=v for k,v in p.items()):raise ValueError('Bad probe')


def schedule(direct):
    return set(sorted(range(N),key=lambda i:(direct[i]['confidence'],i))[:N//2])


def retained(r):
    chunks=sentences(r['text'])
    for start,answer in zip(r['starts'],r['refs'],strict=True):
        if r['text'][start:start+len(answer)]!=answer:
            raise ValueError('Incorrect source offsets')
        if any(a<=start and start+len(answer)<=a+len(text)
               for j,(a,text) in enumerate(chunks) if j in r['idx']):
            return True
    return False


def score(r,answer,stopped,route='full'):
    raw=answer.strip()
    e,f=measure(raw,r['refs'])
    # A literal copy can still be wrong or overly long. Report separately.
    copied=bool(raw) and (raw in r['short' if route=='short' else 'text'] or raw=='UNKNOWN') and stopped
    return dict(exact=e,f1=f,copy=int(copied),complete=bool(stopped))


def records(folder):
    rows=json.loads((folder/'questions.json').read_text())
    direct=json.loads((folder/'direct.json').read_text())
    validate(rows,direct)
    llm=generated(folder,rows)
    hard=schedule(direct)
    decisions=[]
    for i,(r,local) in enumerate(zip(rows,direct,strict=True)):
        for m in (MODES if i<N else MODES[:3]):
            neural={'early':i<N//2,'alternate':i%2==0,'adaptive':i in hard}
            route=('short' if neural[m] else 'direct') if m in neural else m
            pred=local if route=='direct' else llm[f'{i}_{route}']
            cpu=pred['cpu_ms']
            wall=pred['wall_ms']
            if route=='short':
                # Single-threaded lexical lookup. Its process time approximates wall time.
                cpu+=r['retrieval_ms']
                wall+=r['retrieval_ms']
            if m=='adaptive':
                if route=='short':
                    cpu+=local['cpu_ms']
                    wall+=local['wall_ms']
                cpu+=local['rank_share_ms']
                wall+=local['rank_share_ms']
            info=score(r,pred['answer'],pred.get('stopped',True),route)
            decisions.append(dict(i=i,id=r['id'],mode=m,route=route,cpu_ms=cpu,wall_ms=wall,
                                  answer=pred['answer'],**info))
    return rows,llm,decisions


def paired(x,y):
    if len(x)!=len(y):raise ValueError('Unpaired rows')
    return dict(wins=sum(a>b for a,b in zip(x,y)),losses=sum(a<b for a,b in zip(x,y)))


def summarize(folder):
    rows,llm,decisions=records(folder)
    result={'natural':{},'probes':{},'pairs':{}}
    within={}
    for m in MODES:
        items=[r for r in decisions if r['mode']==m and r['i']<N]
        within[m]=[int(r['cpu_ms']<=LIMIT)*r['exact'] for r in items]
        result['natural'][m]=dict(
            correct=sum(r['exact'] for r in items),f1=mean(r['f1'] for r in items),
            literal=sum(r['copy'] for r in items),capped=sum(not r['complete'] for r in items),
            correct_on_time=sum(within[m]),on_time=sum(r['cpu_ms']<=LIMIT for r in items),
            on_time_f1=mean(r['f1']*(r['cpu_ms']<=LIMIT) for r in items),
            median_cpu_ms=median(r['cpu_ms'] for r in items),total_cpu_s=sum(r['cpu_ms'] for r in items)/1000,
            mean_wall_ms=mean(r["wall_ms"] for r in items),
            median_wall_ms=median(r['wall_ms'] for r in items),
            neural_calls=sum(r['route']!='direct' for r in items),
            near_deadline=sum(abs(r['cpu_ms']-LIMIT)<=100 for r in items),
            sensitivity={str(b):sum(r['exact'] for r in items if r['cpu_ms']<=b) for b in (2000,3000,4000,5000,6000,8000)})
        if m in MODES[:3]:
            ps=[r for r in decisions if r['mode']==m and r['i']>=N]
            strict=[int(r['answer'].strip()==rows[r['i']]['refs'][0]) for r in ps]
            result['probes'][m]=dict(strict_changed=sum(strict[::3])+sum(strict[1::3]),
                strict_both=sum(strict[i]*strict[i+1] for i in range(0,len(ps),3)),changed=sum(r['exact'] for r in ps if rows[r['i']]['group']=='changed'),
                both=sum(ps[i]['exact']*ps[i+1]['exact'] for i in range(0,len(ps),3)),
                missing=sum(r['answer'].strip()=='UNKNOWN' for r in ps[2::3]))
    for m in ('full','short','early','alternate'):
        result['pairs'][m]=paired(within['adaptive'],within[m])
    natural=result['natural']
    result['passes']=bool(all(sum(within['adaptive'])>sum(within[m]) for m in result['pairs'])
                          and natural['adaptive']['correct']>=natural['full']['correct']-.05*N)
    result['prompt_tokens']={m:sum(llm[f'{i}_{m}']['input_tokens'] for i in range(N)) for m in ('full','short')}
    result['answer_in_short']=sum(retained(r) for r in rows[:N])
    result['short_vs_full']=paired(within['short'],within['full'])
    return result,decisions


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--save',action='store_true')
    args=parser.parse_args()
    res,decisions=summarize(args.folder)
    if args.save:
        for name,content in [('results',res),('decisions',decisions)]:
            (args.folder/(name+'.json')).write_text(json.dumps(content,indent=2)+'\n')
    print(json.dumps(res,indent=2))
