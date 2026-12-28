"""T-78. Compare six question policies plus a matched-evidence replay."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
import sys
from time import perf_counter_ns

import grow
import resume
from logic import infer, predict, unique
from questions import BUDGETS, fit, run, vote
from reason import Table, indices
from study75 import (KINDS, Space, exact, graph, lookup, measure, neutral, record,
                     subjects, teacher, totals)

POLICIES = ('split','lottery','one','random')
METHODS = ('fixed','combined','replay',*POLICIES)


def init():
    global EXTRAS
    EXTRAS = [Space(graph(i,15),True) for i in range(4)]
    grow.BUDGETS = resume.BUDGETS = BUDGETS


def previous(log, reply, declines):
    trace, old = resume.learn(infer(log),reply,'target',declines)
    return trace,{b:('fixed',old[str(b)][1]) for b in BUDGETS}


def combined(log, reply, declines):
    start, trace, diagrams = grow.grow(log,reply,declines)
    models, replay = {}, {}
    for b in BUDGETS:
        records = log+[(int(q['actual'],16),q['answer']) for q in trace[:b]]
        fs = infer(records)
        models[b] = ('fixed',fs) if fs else ('diagram',diagrams[b])
        t = perf_counter_ns()
        replay[b] = (fit({x:y for x,y in records if y is not None}),perf_counter_ns()-t)
    return start,trace,models,replay


def train(log, reply, declines):
    trace, models, times = {}, {}, {}
    t = perf_counter_ns()
    trace['fixed'],models['fixed'] = previous(log,reply,declines)
    times['fixed'] = perf_counter_ns()-t
    t = perf_counter_ns()
    start,trace['combined'],models['combined'],replay = combined(log,reply,declines)
    times['replay_fit'] = sum(v for _,v in replay.values())
    times['combined'] = perf_counter_ns()-t-times['replay_fit']
    models['replay'] = {b:('new',m) for b,(m,_) in replay.items()}
    for method in POLICIES:
        t = perf_counter_ns()
        trace[method],states = run(log,reply,declines,method)
        times[method] = perf_counter_ns()-t
        models[method] = {b:('new',s) for b,s in states.items()}
    return start,trace,models,times


def results(state,case,test):
    name, model = state
    if name=='fixed':
        rule = unique(model)
        match = 'roots' in case and len(case['vetoes'])==1 and rule==[case['roots'],case['vetoes'][0]]
        return ''.join(predict(model,x) for x in test),match,dict(kind=name,rule=rule,families=len(model))
    if name=='diagram':
        return ''.join(grow.predict(model,x) for x in test),exact(case,model),dict(kind=name,model=model)
    if model['kind']=='diagram':
        match = exact(case,model['model'])
    else:
        blocks = sorted(list(indices(m)) for m in model['blocks'])
        match = ('roots' in case and not model['pending'] and not model['tentative']
                 and list(indices(model['roots']))==case['roots'] and blocks==sorted(case['vetoes']))
    return ''.join(vote(model,x) for x in test),match,model


def score(case,trace,models):
    test = Table(neutral(case['test'])).yes
    yes,exc = (set(map(tuple,case['test'][k])) for k in ('yes','exceptions'))
    gold = ''.join('Y' if p in yes else 'N' for p in test)
    flags = [p in exc for p in test]
    points = {}
    for b in BUDGETS:
        scores = {}
        for name in ('combined', 'fixed','replay',*POLICIES):
            pred,match,model = results(models[name][b],case,test.values())
            seq = trace['combined' if name=='replay' else name][:b]
            baseline = scores['combined']['predictions'] if scores else pred
            scores[name] = dict(**measure(pred,gold,flags,baseline,match), model=model,
                                attempts=len(seq), declined=sum(q['answer'] is None for q in seq))
        points[str(b)] = scores
    return points


def evaluate(case):
    reply = lookup(case['variables'],case['bits']) if 'bits' in case else teacher(case['roots'],case['vetoes'])
    t = perf_counter_ns()
    prior,log = record(Space(neutral(case['train']),True),EXTRAS,reply,case['silent'])
    setup = perf_counter_ns()-t
    start,trace,models,times = train(log,reply,set(case['declines']))
    ms = {k:round(t/1e6,3) for k,t in dict(setup=setup,**times).items()}
    return dict(name=case['name'],group=case['group'],prior=prior,evidence=[(hex(x),y) for x,y in log],
                ms=ms,start=start,trace=trace,points=score(case,trace,models))


def summarize(rows):
    return {g:{str(b):{m:totals([r['points'][str(b)][m] for r in rows if r['group']==g])
                       for m in METHODS} for b in BUDGETS} for g in KINDS}


def main(out):
    out.mkdir(parents=True,exist_ok=False)
    cases = list(subjects(Path(__file__).with_name('lock.sha256').read_bytes()))
    assert len(cases)==96
    with (out/'subjects.jsonl').open('w') as f:
        for case in cases:
            print(json.dumps(case,separators=(',',':')),file=f)
    rows = []
    with ProcessPoolExecutor(max_workers=3,initializer=init) as pool, (out/'results.jsonl').open('w') as f:
        for row in pool.map(evaluate,cases):
            print(json.dumps(row,separators=(',',':')),file=f,flush=True)
            rows.append(row)
    scores = summarize(rows)
    (out/'scores.json').write_text(json.dumps(scores,separators=(',',':'))+'\n')
    for g in KINDS:
        for b in ('32','48'):
            p = scores[g][b]['split']
            print(g,b,p['balanced'],p['wrong'],p['resolved'],p['exceptions'])


if __name__=='__main__':
    main(Path(sys.argv[1]))
