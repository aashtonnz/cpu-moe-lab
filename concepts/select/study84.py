"""Two frozen draws. Label generators and evaluation stay outside decide.py."""
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys
from time import perf_counter_ns

import decide
from grow import grow
import scope
import study80
import study82
from study75 import (Space, Table, lookup, measure, neutral, record, teacher,
                     totals, truth, assignment)
from study78 import BUDGETS, results

METHODS = ('prior','adaptive','replay','diagram')
DRAWS = ('first','second')
GROUPS = dict(structured=study82.GROUPS[:3], other=('both','parity','majority'),
              stress=study82.TARGET[1:], all=study82.GROUPS)


def subjects(draw):
    assert draw in DRAWS
    seed = Path(__file__).with_name('lock.sha256').read_bytes()
    return list(study82.subjects(seed+b'/'+draw.encode()))


def train(log,reply,declines):
    t = [perf_counter_ns()]
    prior,a = scope.strategy(log,reply,declines,True)
    t.append(perf_counter_ns())
    adaptive,b,replay = decide.strategy(log,reply,declines)
    t.append(perf_counter_ns())
    _,trace,d = grow(log,reply,declines)
    t.append(perf_counter_ns())
    times = {k:round((end-start)/1e6,3) for k,start,end in zip(('prior','adaptive','diagram'),t,t[1:])}
    records = dict(prior=prior,adaptive=adaptive,diagram=dict(trace=trace))
    models = dict(prior=a,adaptive=b,replay=replay,diagram={n:('diagram',m) for n,m in d.items()})
    return records,models,times


def readout(state,case,xs):
    name,m = state
    if name!='choice':
        return study82.readout(state,case,xs)
    if m['kind'] in ('search','multiple'):
        pred,match,_ = results(('new',m['rule']),case,xs)
        return pred,match and m['kind']=='multiple',m
    pred = ''.join(decide.predict(m,x) for x in xs)
    features,values = truth(case)
    identified = m['roots']
    for s in m['parts']:
        if s['failed']:
            if s['pool']!=s['required']:
                return pred,False,m
            identified |= s['pool']
        elif 0 not in s['missing']:
            return pred,False,m
    exact = identified==sum(1<<k for k in features) and all(
        decide.predict(m,sum(1<<k for j,k in enumerate(features) if i>>j & 1))=='NY'[y]
        for i,y in enumerate(values))
    return pred,exact,m


def evaluate(case):
    t = perf_counter_ns()
    reply = lookup(case['variables'],case['bits']) if 'bits' in case else teacher(case['roots'],case['vetoes'])
    prior,log = record(Space(neutral(case['train']),True),study80.EXTRAS,reply,case['silent'])
    setup = round((perf_counter_ns()-t)/1e6,3)
    records,models,ms = train(log,reply,set(case['declines']))
    ms['setup'] = setup
    test = Table(neutral(case['test'])).yes
    yes,exc = (set(map(tuple,case['test'][k])) for k in ('yes','exceptions'))
    gold = ''.join('Y' if p in yes else 'N' for p in test)
    flags = [p in exc for p in test]
    bypass = [False]*len(test)
    if case['group'] in study82.TARGET:
        choices = [study82.deliveries(case['group'],assignment(x,case['variables'])) for x in test.values()]
        assert gold==''.join('Y' if any(v) else 'N' for v in choices)
        flags = [bool(v) and not any(v) for v in choices]
        bypass = [any(v) and not all(v) for v in choices]
    points = {}
    for b in BUDGETS:
        scores = {}
        for method in METHODS:
            pred,match,model = readout(models[method][b],case,test.values())
            ref = scores['prior']['predictions'] if scores else pred
            scores[method] = dict(**measure(pred,gold,flags,ref,match),model=model,
                                  bypass=sum(bypass),passed=sum(v and y=='Y' for v,y in zip(bypass,pred)),
                                  attempts=0 if method=='replay' else b,
                                  declined=0 if method=='replay' else sum(i<b for i in case['declines']))
        points[str(b)] = scores
    return dict(name=case['name'],group=case['group'],prior=prior,evidence=[(hex(x),y) for x,y in log],
                ms=ms,records=records,points=points,compatible=study80.compatible(case))


def summarize(rows):
    out = {}
    for g in (*study82.GROUPS,*GROUPS):
        sub = [r for r in rows if r['group'] in GROUPS.get(g,[g])]
        out[g] = dict(subjects=len(sub))
        for b in map(str,BUDGETS):
            out[g][b] = {m:totals([r['points'][b][m] for r in sub]) for m in METHODS}
    return out


def run(root,draw):
    root.mkdir(parents=True,exist_ok=False)
    cases = subjects(draw)
    assert len(cases)==228
    with (root/'subjects.jsonl').open('w') as f:
        for case in cases:
            print(json.dumps(case,separators=(',',':')),file=f)
    rows = []
    with ProcessPoolExecutor(max_workers=3,initializer=study80.init) as pool,(root/'results.jsonl').open('w') as f:
        for row in pool.map(evaluate,cases):
            print(json.dumps(row,separators=(',',':')),file=f,flush=True)
            rows.append(row)
    scores = summarize(rows)
    (root/'scores.json').write_text(json.dumps(scores,separators=(',',':'))+'\n')
    for g,v in scores.items():
        p = v['48']['adaptive']
        print(draw,g,p['correct'],p['wrong'],p['resolved'],p['exceptions'],p['exact'],flush=True)


if __name__=='__main__':
    for draw in DRAWS:
        run(Path(sys.argv[1])/draw,draw)
