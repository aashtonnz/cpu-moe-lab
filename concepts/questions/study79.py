"""T-79. Repeat with a fresh seed, testing the effect of one early intervention."""
import json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import sys
from time import perf_counter_ns

from probe import guard, learn
from study78 import (BUDGETS, KINDS, Table, combined, init, lookup, measure, neutral,
                     record, results, run, Space, subjects, teacher, totals)
import study78

METHODS = ('combined','split','guard','probe','checked','lottery_checked')


def replay_guard(log,trace,states):
    data = {x:y for x,y in log if y is not None}
    out = {}
    i = 0
    for b in BUDGETS:
        while i<b:
            q = trace[i]
            if q['answer'] is not None:
                data[int(q['actual'],16)] = q['answer']
            i += 1
        out[b] = guard(data,states[b])
    return out


def train(log,reply,declines):
    trace, states, times = {}, {}, {}
    t = perf_counter_ns()
    start, trace['combined'], states['combined'], replay = combined(log,reply,declines)
    times['combined'] = perf_counter_ns()-t-sum(v for _,v in replay.values())
    t = perf_counter_ns()
    trace['split'], raw = run(log,reply,declines,'split')
    states['split'] = {b:('new',m) for b,m in raw.items()}
    states['guard'] = replay_guard(log,trace['split'],raw)
    times['split_with_guard'] = perf_counter_ns()-t
    t = perf_counter_ns()
    trace['probe'], states['probe'], states['checked'] = learn(log,reply,declines)
    times['probe_with_guard'] = perf_counter_ns()-t
    t = perf_counter_ns()
    trace['lottery'], _, states['lottery_checked'] = learn(log,reply,declines,'lottery')
    times['lottery_with_guard'] = perf_counter_ns()-t
    return start,trace,states,times


def evaluate(case):
    reply = lookup(case['variables'],case['bits']) if 'bits' in case else teacher(case['roots'],case['vetoes'])
    t = perf_counter_ns()
    prior,log = record(Space(neutral(case['train']),True),study78.EXTRAS,reply,case['silent'])
    setup = perf_counter_ns()-t
    start,trace,models,times = train(log,reply,set(case['declines']))
    ms = {k:round(t/1e6,3) for k,t in dict(setup=setup,**times).items()}
    test = Table(neutral(case['test'])).yes
    yes,exc = (set(map(tuple,case['test'][k])) for k in ('yes','exceptions'))
    gold = ''.join('Y' if p in yes else 'N' for p in test)
    flags = [p in exc for p in test]
    points = {}
    for b in BUDGETS:
        scores = {}
        for m in METHODS:
            pred,match,model = results(models[m][b],case,test.values())
            baseline = scores['combined']['predictions'] if scores else pred
            scores[m] = dict(**measure(pred,gold,flags,baseline,match), model=model,
                             attempts=b, declined=sum(i<b for i in case['declines']))
        points[str(b)] = scores
    return dict(name=case['name'],group=case['group'],prior=prior,evidence=[(hex(x),y) for x,y in log],
                ms=ms,start=start,trace=trace,points=points)


def summarize(rows):
    return {g:{str(b):{m:totals([r['points'][str(b)][m] for r in rows if r['group']==g])
                       for m in METHODS} for b in BUDGETS} for g in KINDS}


def main(out):
    out.mkdir(parents=True,exist_ok=False)
    cases = list(subjects(Path(__file__).with_name('probe.sha256').read_bytes()))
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
            p = scores[g][b]['checked']
            print(g,b,p['balanced'],p['wrong'],p['resolved'],p['exceptions'])


if __name__=='__main__':
    main(Path(sys.argv[1]))
