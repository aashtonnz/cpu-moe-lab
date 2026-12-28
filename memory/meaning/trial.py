"""Blind quartet comparison. Only rules and question strings go to predict()."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from interpret import Classifier, predict, decide
from score import grade

METHODS=('previous','fields','warnings','familiar','words','guarded_words',
         'context','guarded_context','agreement')
VARIANTS=('base','paraphrase','change','unsupported')


def validate(rows):
    keys=Counter((r['group'],r['variant']) for r in rows)
    if keys!=Counter((i,v) for i in range(1,25) for v in VARIANTS):
        raise ValueError('Missing or duplicated group members')
    for group in range(1,25):
        parts={r['variant']:r for r in rows if r['group']==group}
        a,b,c,d=[parts[k] for k in VARIANTS]
        if any(a[k]!=b[k] for k in ('events','query','expected')) or a['expected']==c['expected']:
            raise ValueError(('Invalid contrast',group))
        if d['expected']!='CLARIFY' or d['events'] is not None or d['query'] is not None:
            raise ValueError(('Bad control',group))
        for row in [a,b,c]:
            if decide(row['events'],row['query'])['answer']!=row['expected']:
                raise ValueError(('Bad gold',row))
    if Counter(r['query'][0] for r in rows if r['variant']=='base')!={'free':12,'when':12}:
        raise ValueError('Unbalanced questions')


def summarize(rows):
    ordinary=[r for r in rows if r['variant']!='unsupported']
    unsupported=[r for r in rows if r['variant']=='unsupported']
    answers=[r for r in ordinary if not r['refused']]
    group_ids={r['group'] for r in rows}
    def success(*ks):
        return sum(all(r['verified'] for r in rows if r['group']==i and r['variant'] in ks)
                   for i in group_ids)
    def elapsed(items):
        return round(median(r['us'] for r in items),2) if items else None
    return dict(verified=sum(r['verified'] for r in ordinary),
                refused=sum(r['refused'] for r in ordinary),
                wrong=sum(r['wrong'] for r in ordinary),
                wrong_evidence=sum(r['correct'] and not r['verified'] for r in ordinary),
                false_free=sum(r['false_free'] for r in ordinary),
                unsupported_accepted=sum(not r['refused'] for r in unsupported),
                unsupported_free=sum(r['result']['answer']=='FREE' for r in unsupported),
                base=success('base'),paraphrase=success('paraphrase'),change=success('change'),
                preserved=success('base','paraphrase'),changed=success('base','change'),
                complete=success(*VARIANTS),median_us=elapsed(ordinary),accepted_us=elapsed(answers),
                unsupported_us=elapsed(unsupported))


def trial(data,model,method):
    rows=[]
    for row in data:
        args=row['rules'],row['question'],model,method
        result=predict(*args)
        times=[]
        for _ in range(7):
            start=perf_counter_ns()
            again=predict(*args)
            times.append((perf_counter_ns()-start)/1000)
            if again!=result:
                raise ValueError('Inconsistent prediction')
        rows.append(dict(**row,**grade(row,result),us=median(times),result=result))
    return rows,summarize(rows)


if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('source',type=Path)
    p.add_argument('folder',type=Path)
    p.add_argument('out',type=Path)
    args=p.parse_args()
    data=json.loads(args.source.read_text())
    validate(data)
    model=Classifier(args.folder)
    args.out.mkdir(exist_ok=False,parents=True)
    summary={}
    for method in METHODS:
        rows,summary[method]=trial(data,model,method)
        (args.out/(method+'.json')).write_text(json.dumps(rows)+'\n')
        print(method,summary[method],flush=True)
    (args.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
