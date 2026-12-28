"""Separate generation, learner and scorer. Run with PYTHONPATH=concepts."""
import json
import sys
from pathlib import Path
from statistics import mean, median
from time import perf_counter_ns

from reason import Graph, indices
from learn import METHODS, BUDGETS, Space, expression, fit, BASE


def score(test, gold, exceptions, mask):
    codes = {'yes': 'Y', 'no': 'N', 'conflict': 'B', 'unknown': '?'}
    predictions = {p: codes[test.predict(mask, p)] for p in test.yes}
    def counts(items):
        return dict(tp=sum(predictions[p] == 'Y' and p in gold for p in items),
                    tn=sum(predictions[p] == 'N' and p not in gold for p in items),
                    fp=sum(predictions[p] == 'Y' and p not in gold for p in items),
                    fn=sum(predictions[p] == 'N' and p in gold for p in items),
                    unknown=sum(predictions[p] == '?' for p in items),
                    blocked=sum(predictions[p] == 'B' for p in items))
    n = counts(predictions)
    balanced = (n['tp']/len(gold) + n['tn']/(len(test.yes)-len(gold)))/2
    return dict(**n, balanced=balanced, exceptions=counts(exceptions),
                predictions=''.join(predictions.values()), left=mask.bit_count(),
                rule=expression(next(indices(mask))) if mask.bit_count()==1 else None)


def evaluate(row):
    a, b = (Graph.read(row[k]) for k in ('train', 'test'))
    if set(a.nodes) & set(b.nodes):
        raise ValueError('Overlapping objects')
    y, z = (set(map(tuple, row[k]['yes'])) for k in ('train', 'test'))
    exc = set(map(tuple, row['test']['exceptions']))
    fits = {}
    for method in METHODS:
        start = perf_counter_ns()
        trace, states = fit(a, y.__contains__, method)
        fits[method] = (trace, states, (perf_counter_ns()-start)/1e6)
    test, train = Space(b, True), Space(a, True)
    all_rules = train.learn((p, p in y) for p in train.yes)
    base = all_rules & ((1 << BASE)-1)
    result = {}
    for method, (trace, states, ms) in fits.items():
        points = {}
        for k, (n, mask) in states.items():
            log = [(q['pair'], q['yes']) for q in trace[:n]]
            reference = train.learn(log)
            if method != 'wide' and not any(q['grew'] for q in trace[:n]):
                reference &= (1 << BASE)-1
            if mask != reference:
                raise ValueError('Replay mismatch')
            points[str(k)] = dict(questions=n, grew=any(q['grew'] for q in trace[:n]),
                                  **score(test, z, exc, mask))
        result[method] = dict(trace=trace, points=points, ms=round(ms, 4))
    return dict(name=row['name'], kind=row['kind'], methods=result, base_left=base.bit_count(),
                exhaustive=score(test, z, exc, all_rules))


def totals(points):
    def sums(items):
        return dict(correct=sum(p['tp'] + p['tn'] for p in items),
                    wrong=sum(p['fp'] + p['fn'] for p in items),
                    unknown=sum(p['unknown'] for p in items), blocked=sum(p['blocked'] for p in items))
    return dict(**sums(points), balanced=round(mean(p['balanced'] for p in points), 6),
                exceptions=sums([p['exceptions'] for p in points]),
                perfect=sum(p['tp']+p['tn']==len(p['predictions']) for p in points),
                repairs=sum(p.get('grew', False) for p in points),
                recovered=sum(p.get('grew', False) and p['tp']+p['tn']==len(p['predictions']) for p in points),
                questions=sum(p.get('questions', 210) for p in points))


def summarize(rows):
    result = {}
    for kind in ['all'] + sorted({r['kind'] for r in rows}):
        subset = [r for r in rows if kind == 'all' or r['kind'] == kind]
        result[kind] = {m: {str(k):totals([r['methods'][m]['points'][str(k)] for r in subset])
                            for k in BUDGETS} for m in METHODS}
        result[kind]['exhaustive'] = totals([r['exhaustive'] for r in subset])
    return result


def run(cases, out):
    out.mkdir(parents=True, exist_ok=False)
    rows = []
    with (out/'results.jsonl').open('w') as f:
        for line in cases.read_text().splitlines():
            row = evaluate(json.loads(line))
            print(json.dumps(row, separators=(',', ':')), file=f, flush=True)
            rows.append(row)
    summary = summarize(rows)
    (out/'scores.json').write_text(json.dumps(summary, separators=(',', ':'))+'\n')
    for m in METHODS:
        print(m, median(r['methods'][m]['ms'] for r in rows), summary['all'][m]['32'])


if __name__ == '__main__':
    run(Path(sys.argv[1]), Path(sys.argv[2]))
