"""Fresh comparison of two follow-up policies after the same recorded proof."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from time import perf_counter_ns
import json
import sys

from logic import build, paths
from questions import BUDGETS, fit, question
from probe import guard, probe
from study75 import (Space, Table, lookup, measure, neutral, record, teacher, totals)
from study78 import results
import study80

METHODS = (*study80.METHODS, 'continue')


def continued(log,reply,declines,active):
    # Share the paid history through the first contradiction. Reconstruct the
    # T-79 probe flag from that prefix. No later active observations enter here.
    data = {x:y for x,y in log if y is not None}
    first = active['first']
    end = 48 if first is None else first
    trace,states = [],{}
    checked = False
    for b in BUDGETS:
        while len(trace)<b:
            step = len(trace)
            if step<end:
                item = active['trace'][step]
                x,y = int(item['actual'],16),item['answer']
            else:
                req = probe(data,checked)
                if req is None:
                    req,kind,_ = question(data,step,'split')
                else:
                    kind = 'probe'
                g = build(req)
                x = paths(g,(0,1))
                assert x not in data
                y = None if step in declines else reply(g,(0,1))
                item = dict(request=hex(req),actual=hex(x),purpose=kind,answer=y)
            if y is not None:
                data[x] = y
                if item['purpose']=='probe':
                    checked = True
            trace.append(item)
        states[b] = guard(data,fit(data))
    return dict(trace=trace),states


def evaluate(case):
    reply = lookup(case['variables'],case['bits']) if 'bits' in case else teacher(case['roots'],case['vetoes'])
    t = perf_counter_ns()
    prior,log = record(Space(neutral(case['train']),True),study80.EXTRAS,reply,case['silent'])
    setup = perf_counter_ns()-t
    declines = set(case['declines'])
    records,models,times = study80.train(log,reply,declines)
    t = perf_counter_ns()
    records['continue'],models['continue'] = continued(log,reply,declines,records['active'])
    times['branch_replay'] = perf_counter_ns()-t
    ms = {k:round(t/1e6,3) for k,t in dict(setup=setup,**times).items()}
    points = study80.score(case,models)
    test = Table(neutral(case['test'])).yes
    yes,exc = (set(map(tuple,case['test'][k])) for k in ('yes','exceptions'))
    gold = ''.join('Y' if p in yes else 'N' for p in test)
    flags = [p in exc for p in test]
    for b in BUDGETS:
        scores = points[str(b)]
        pred,match,model = results(models['continue'][b],case,test.values())
        scores['continue'] = dict(**measure(pred,gold,flags,scores['prior']['predictions'],match),
                                  model=model,attempts=b,declined=sum(i<b for i in declines))
    return dict(name=case['name'],group=case['group'],prior=prior,evidence=[(hex(x),y) for x,y in log],
                ms=ms,records=records,points=points,compatible=study80.compatible(case))


def summarize(rows):
    summary = study80.summarize(rows)
    for g,v in summary.items():
        sub = [r for r in rows if r['group']==g or (g=='structured' and r['group'] in study80.GROUPS[:3])
               or (g=='novel' and r['group'] in study80.NOVEL)]
        assert len(sub)==v['subjects']
        for b in map(str,BUDGETS):
            v[b]['continue'] = totals([r['points'][b]['continue'] for r in sub])
    return summary


def main(root):
    root.mkdir(parents=True,exist_ok=False)
    cases = list(study80.subjects(Path(__file__).with_name('branch.sha256').read_bytes()))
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
        a,c = v['48']['replay'],v['48']['continue']
        print(g,a['balanced'],c['balanced'],a['wrong'],c['wrong'])


if __name__=='__main__':
    main(Path(sys.argv[1]))
