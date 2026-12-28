"""Test fresh paired schedules. No pair labels or reference values enter inference."""
from argparse import ArgumentParser
from collections import Counter
from functools import partial
import json
from pathlib import Path
from statistics import median
from time import perf_counter_ns
from schedule import Reader, decide, predict


def methods(folder):
    route=Reader(folder/'route')
    yield 'routing',route.predict
    yield 'grammar',predict
    for key in ['route','scratch42','warm42','scratch43','warm43','scratch44','warm44',
                'large-scratch','large-warm']:
        net=Reader(folder/key)
        for strict in (False,True):
            yield key+('-strict' if strict else '-basic'),partial(predict,net=net,strict=strict)


def validate(rows):
    if Counter(r['pair'] for r in rows if r['pair'] is not None)!=Counter({k:2 for k in range(1,21)}):
        raise ValueError('Ordinary pairs')
    if Counter(r['control'] for r in rows if r['control'] is not None)!=Counter({k:2 for k in range(1,13)}):
        raise ValueError('Control pairs')
    for key,count in [('pair',20),('control',12)]:
        for k in range(1,count+1):
            a,b=[r for r in rows if r[key]==k]
            if (a['expected']==b['expected'] or
                (key=='control')!=('CLARIFY' in [a['expected'],b['expected']])):
                raise ValueError((key,k))
    for r in rows:
        if (r['pair'] is None)==(r['control'] is None):
            raise ValueError('Bad pair')
        if r['expected']=='CLARIFY':
            if r['events'] is not None or r['query'] is not None:
                raise ValueError('Rejection record')
        else:
            dec=decide(r['events'],r['query'])
            if dec['answer']!=r['expected']:
                raise ValueError((r,dec))


def grade(row,result):
    ans=result['answer']
    right=ans==row['expected']
    require_reject=row['expected']=='CLARIFY'
    exact=not require_reject and result.get('events')==row['events'] and result.get('query')==row['query']
    evidence=exact and result.get('support')==decide(row['events'],row['query'])['support']
    return dict(correct=right,verified=right and (require_reject or evidence),
                exact=exact,wrong=ans!='CLARIFY' and not right,
                false_free=ans=='FREE' and not right,refused=ans=='CLARIFY')


def summarize(rows):
    main=[r for r in rows if r['pair'] is not None]
    controls=[r for r in rows if r['control'] is not None]
    bases=[r for r in controls if r['expected']!='CLARIFY']
    rejects=[r for r in controls if r['expected']=='CLARIFY']
    def pairs(group,id_key):
        return sum(all(r['verified'] for r in group if r[id_key]==k) for k in {r[id_key] for r in group})
    def count(group,key):
        return sum(r[key] for r in group)
    out={k:count(main,k) for k in ('correct','verified','exact','refused','wrong','false_free')}
    out.update(pairs=pairs(main,'pair'),start=sum(r['verified'] for r in main if r['query'][0]=='when'),
               availability=sum(r['verified'] for r in main if r['query'][0]=='free'),
               bases=count(bases,'verified'),base_wrong=count(bases,'wrong'),
               rejected=count(rejects,'verified'),control_pairs=pairs(controls,'control'),
               control_false_free=count(controls,'false_free'),
               median_us=round(median(r['us'] for r in main),2))
    return out


def evaluate(rows,method,repeats=31):
    records=[]
    for row in rows:
        args=row['rules'],row['question']
        result=method(*args)
        samples=[]
        for i in range(repeats):
            start=perf_counter_ns()
            again=method(*args)
            samples.append((perf_counter_ns()-start)/1000)
            if again!=result:
                raise ValueError('Not repeatable')
        records.append(dict(**row,**grade(row,result),result=result,us=median(samples)))
    return records,summarize(records)


if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('cases',type=Path)
    p.add_argument('models',type=Path)
    p.add_argument('results',type=Path)
    args=p.parse_args()
    data=json.loads(args.cases.read_text())
    validate(data)
    args.results.mkdir(parents=True,exist_ok=False)
    summary={}
    for name,method in methods(args.models):
        records,summary[name]=evaluate(data,method)
        (args.results/(name+'.json')).write_text(json.dumps(records)+'\n')
        print(name,summary[name],flush=True)
    (args.results/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
