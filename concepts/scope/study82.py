"""Vary routes under matched conditions, then compare two ways to update."""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import random
import sys
from time import perf_counter_ns

import choose
from grow import grow
import scope
import study80
from study75 import (Space, Table, assignment, lookup, measure, neutral, record, table_scene,
                     teacher, totals, truth)
from study78 import BUDGETS,results

METHODS = ('previous','paired','repair','diagram')
TARGET = ('local','open','three_local','compound')
GROUPS = (*study80.GROUPS,*TARGET[1:])


def formula(kind):
    # Each entry gives the indices of all the obstacles for a particular route.
    # All obstacles listed under a route must occur together to block it.
    return dict(local=[[2],[3]],open=[[2],[]],three_local=[[3],[4],[5]],
                compound=[[2,3],[4,5]])[kind]


def deliveries(kind,code):
    return [not group or not all(code>>k&1 for k in group)
            for i,group in enumerate(formula(kind)) if code>>i&1]


def subjects(seed):
    yield from study80.subjects(seed)
    rng = random.Random(b'scope'+seed)
    for kind,n,start,count in [('local',4,12,36),('open',3,0,16),('three_local',6,0,16),('compound',6,0,16)]:
        bits = [int(any(deliveries(kind,x))) for x in range(1<<n)]
        for i in range(start,start+count):
            variables = rng.sample(range(258),n)
            yield dict(name=f'{kind}-{i+1:02d}',kind=kind,group=kind,variables=variables,bits=bits,
                       silent=i%4==0,declines=[j+rng.randrange(4) for j in range(0,48,4)],
                       train=table_scene(rng,15,variables,bits),test=table_scene(rng,16,variables,bits))


def fit(log,reply,declines):
    records,models,times = {},{},{}
    for name in METHODS:
        t = perf_counter_ns()
        if name=='previous':
            records[name],models[name],_ = choose.strategy(log,reply,declines,True)
        elif name=='diagram':
            _,trace,ds = grow(log,reply,declines)
            records[name] = dict(trace=trace,first=None)
            models[name] = {b:('diagram',ds[b]) for b in BUDGETS}
        else:
            records[name],models[name] = scope.strategy(log,reply,declines,name=='repair')
        times[name] = perf_counter_ns()-t
    return records,models,times


def readout(state,case,xs):
    method,model = state
    if method!='local':
        return results(state,case,xs)
    pred = ''.join(scope.predict(model,x) for x in xs)
    variables,bits = truth(case)
    features = set(model['routes'])
    for choices in model['options']:
        features.update(x for x in choices if x)
    match = (all(len(v)==1 for v in model['options']) and
             features=={1<<i for i in variables} and all(
                 scope.predict(model,sum(1<<f for j,f in enumerate(variables) if i>>j&1))=='NY'[y]
                 for i,y in enumerate(bits)))
    return pred,match,model


def evaluate(case):
    reply = lookup(case['variables'],case['bits']) if 'bits' in case else teacher(case['roots'],case['vetoes'])
    t = perf_counter_ns()
    prior,log = record(Space(neutral(case['train']),True),study80.EXTRAS,reply,case['silent'])
    setup = perf_counter_ns()-t
    records,models,times = fit(log,reply,set(case['declines']))
    ms = {k:round(t/1e6,3) for k,t in dict(setup=setup,**times).items()}
    # The test graph and hidden mechanism first enter scoring here.
    test = Table(neutral(case['test'])).yes
    yes,exc = (set(map(tuple,case['test'][k])) for k in ('yes','exceptions'))
    gold = ''.join('Y' if p in yes else 'N' for p in test)
    flags = [p in exc for p in test]
    bypass = [False]*len(test)
    if case['group'] in TARGET:
        choices = [deliveries(case['group'],assignment(x,case['variables'])) for x in test.values()]
        assert gold==''.join('Y' if any(v) else 'N' for v in choices)
        flags = [bool(v) and not any(v) for v in choices]
        bypass = [any(v) and not all(v) for v in choices]
    points = {}
    for b in BUDGETS:
        scores = {}
        for method in METHODS:
            pred,match,model = readout(models[method][b],case,test.values())
            ref = scores['previous']['predictions'] if scores else pred
            first = records[method]['first']
            scores[method] = dict(**measure(pred,gold,flags,ref,match),model=model,
                                  bypass=sum(bypass),passed=sum(v and y=='Y' for v,y in zip(bypass,pred)),
                                  changed=int(first is not None and first<=b),kept=int(model['kind']=='local'),
                                  attempts=b,declined=sum(i<b for i in case['declines']))
        points[str(b)] = scores
    return dict(name=case['name'],group=case['group'],prior=prior,evidence=[(hex(x),y) for x,y in log],
                ms=ms,records=records,points=points,compatible=study80.compatible(case))


def summarize(rows):
    out = {}
    for g in (*GROUPS,'structured','other','stress'):
        members = {'structured':GROUPS[:3],'other':('both','majority','parity'),'stress':TARGET[1:]}.get(g,[g])
        sub = [r for r in rows if r['group'] in members]
        out[g] = dict(subjects=len(sub),compatible=sum(r['compatible'] for r in sub))
        for b in map(str,BUDGETS):
            out[g][b] = {m:totals([r['points'][b][m] for r in sub]) for m in METHODS}
    return out


def main(root):
    root.mkdir(parents=True,exist_ok=False)
    cases = list(subjects(Path(__file__).with_name('lock.sha256').read_bytes()))
    assert len(cases)==228
    with (root/'subjects.jsonl').open('w') as f:
        for c in cases:
            print(json.dumps(c,separators=(',',':')),file=f)
    rows = []
    with ProcessPoolExecutor(max_workers=3,initializer=study80.init) as pool,(root/'results.jsonl').open('w') as f:
        for row in pool.map(evaluate,cases):
            print(json.dumps(row,separators=(',',':')),file=f,flush=True)
            rows.append(row)
    summary = summarize(rows)
    (root/'scores.json').write_text(json.dumps(summary,separators=(',',':'))+'\n')
    for g,v in summary.items():
        p = v['48']['repair']
        print(g,p['changed'],p['kept'],p['balanced'],p['wrong'],p['resolved'],p['exceptions'])


if __name__=='__main__':
    main(Path(sys.argv[1]))
