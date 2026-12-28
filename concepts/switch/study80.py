"""Paired switch tests with stationary, noiseless hidden rules."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys
import json
import random
from time import perf_counter_ns

import grow
from choose import strategy
from probe import learn
from study75 import (Space, Table, graph, lookup, measure, neutral, record, subjects as old,
                     table_scene, teacher, totals, truth)
from study78 import BUDGETS, results

NOVEL = ('both','parity','majority','local')
GROUPS = ('controls','three_routes','two_vetoes',*NOVEL,'table5','table9')
METHODS = ('prior','diagram','passive','active','replay')


def compatible(case):
    # On a formal truth table the true singleton inputs uniquely identify
    # the routes. Check that all other inputs can only block monotonically.
    features,bits = truth(case)
    routes = sum(1<<i for i in range(len(features)) if bits[1<<i])
    allowed = {x & ~routes for x,y in enumerate(bits) if y}
    return bool(routes) and all(bool(y)==bool(x & routes and (x & ~routes) in allowed)
                                for x,y in enumerate(bits)) and all(
        x ^ (1<<j) in allowed for x in allowed for j in range(len(features)) if x>>j&1)


def subjects(seed):
    for case in old(seed):
        if case['group']=='boundary':
            case['group']=case['kind']
        yield case
    rng = random.Random(b'unfamiliar'+seed)
    for group,n,formula in [
        ('both',2,lambda x: x==3),
        ('parity',3,lambda x: x.bit_count()%2),
        ('majority',3,lambda x: x.bit_count()>=2),
        ('local',4,lambda x: (x&5)==1 or (x&10)==2)]:
        bits = [int(formula(x)) for x in range(1<<n)]
        for i in range(12):
            variables = rng.sample(range(258),n)
            yield dict(name=f'{group}-{i+1:02d}',kind=group,group=group,
                       variables=variables,bits=bits,silent=i%4==0,
                       declines=[j+rng.randrange(4) for j in range(0,48,4)],
                       train=table_scene(rng,15,variables,bits),test=table_scene(rng,16,variables,bits))


def init():
    global EXTRAS
    EXTRAS = [Space(graph(i,15),True) for i in range(4)]
    grow.BUDGETS = BUDGETS


def train(log,reply,declines):
    records,models,times = {},{},{}
    t = perf_counter_ns()
    trace,_,models['prior'] = learn(log,reply,declines)
    records['prior'] = dict(trace=trace)
    times['prior'] = perf_counter_ns()-t
    t = perf_counter_ns()
    _,trace,diagrams = grow.grow(log,reply,declines)
    models['diagram'] = {b:('diagram',diagrams[b]) for b in BUDGETS}
    records['diagram'] = dict(trace=trace)
    times['diagram'] = perf_counter_ns()-t
    for method in ('passive','active'):
        t = perf_counter_ns()
        records[method],models[method],retained = strategy(log,reply,declines,method=='active')
        times[method] = perf_counter_ns()-t
        if method=='active':
            models['replay'] = retained
    return records,models,times


def score(case,models):
    test = Table(neutral(case['test'])).yes
    yes,exc = (set(map(tuple,case['test'][k])) for k in ('yes','exceptions'))
    gold = ''.join('Y' if p in yes else 'N' for p in test)
    flags = [p in exc for p in test]
    points = {}
    for b in BUDGETS:
        scores = {}
        for m in METHODS:
            pred,match,model = results(models[m][b],case,test.values())
            ref = scores['prior']['predictions'] if scores else pred
            scores[m] = dict(**measure(pred,gold,flags,ref,match),model=model,
                             attempts=b, declined=sum(i<b for i in case['declines']))
        points[str(b)] = scores
    return points


def evaluate(case):
    reply = lookup(case['variables'],case['bits']) if 'bits' in case else teacher(case['roots'],case['vetoes'])
    t = perf_counter_ns()
    prior,log = record(Space(neutral(case['train']),True),EXTRAS,reply,case['silent'])
    setup = perf_counter_ns()-t
    records,models,times = train(log,reply,set(case['declines']))
    ms = {k:round(t/1e6,3) for k,t in dict(setup=setup,**times).items()}
    return dict(name=case['name'],group=case['group'],prior=prior,evidence=[(hex(x),y) for x,y in log],
                ms=ms,records=records,points=score(case,models),compatible=compatible(case))


def summarize(rows):
    out = {}
    for g in (*GROUPS,'structured','novel'):
        sub = [r for r in rows if r['group']==g or (g=='structured' and r['group'] in GROUPS[:3])
               or (g=='novel' and r['group'] in NOVEL)]
        out[g] = dict(subjects=len(sub),compatible=sum(r['compatible'] for r in sub))
        for b in BUDGETS:
            scores = {m:totals([r['points'][str(b)][m] for r in sub]) for m in METHODS}
            for m in ('passive','active'):
                switched = [r for r in sub if r['records'][m]['first'] is not None and r['records'][m]['first']<=b]
                scores[m].update(switches=len(switched),false_switches=sum(r['compatible'] for r in switched))
            out[g][str(b)] = scores
    return out


def main(root):
    root.mkdir(parents=True,exist_ok=False)
    cases = list(subjects(Path(__file__).with_name('lock.sha256').read_bytes()))
    assert len(cases)==144
    with (root/'subjects.jsonl').open('w') as f:
        for c in cases:
            print(json.dumps(c,separators=(',',':')),file=f)
    rows = []
    with ProcessPoolExecutor(max_workers=3,initializer=init) as pool,(root/'results.jsonl').open('w') as f:
        for row in pool.map(evaluate,cases):
            print(json.dumps(row,separators=(',',':')),file=f,flush=True)
            rows.append(row)
    summary = summarize(rows)
    (root/'scores.json').write_text(json.dumps(summary,separators=(',',':'))+'\n')
    for g,v in summary.items():
        p = v['48']['active']
        print(g,p['switches'],p['balanced'],p['wrong'],p['resolved'],p['exceptions'])


if __name__=='__main__':
    main(Path(sys.argv[1]))
