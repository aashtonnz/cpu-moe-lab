"""Post-hoc paired T-67 control. Vary number of extra situations and link density."""
import json
import random
import sys
from pathlib import Path

from variety import neutral, teacher, prefix, learn, judge, Space, Graph
from study import totals

ARMS = [(n, p) for n in (1, 4) for p in (9, 15)]


def graph(i, percent):
    rng = random.Random(6700+i)
    edges = frozenset((a,t,b) for a in range(15) for b in range(15) if a != b
                      for t in (1,2,3) if rng.random() < percent/100)
    return Graph(tuple(map(str, range(15))), edges)


def run(row, configs):
    g = neutral(row['train'])
    target = {k:row[k] for k in ('kind','rules')}
    log = prefix(g, teacher(target, [g]))
    train = Space(g, True)
    runs = {}
    for n, p in ARMS:
        extra, tables = configs[p]
        reply = teacher(target, [g, *extra[:n]])
        runs[f'{n}x{p}'] = learn([train, *tables[:n]], reply, log, True)
    test = Space(neutral(row['test']), True)
    gold, exc = (set(map(tuple,row['test'][k])) for k in ('yes','exceptions'))
    out = {}
    for key,(trace, states, space) in runs.items():
        out[key] = dict(trace=trace, final=judge(test,gold,exc,space,states['64']))
    return dict(name=row['name'], kind=row['kind'], methods=out)


def summary(rows):
    scores = {}
    for group in ('covered', 'triple'):
        subset = [r for r in rows if (r['kind']=='triple')==(group=='triple')]
        scores[group] = {}
        for key in rows[0]['methods']:
            v = totals([r['methods'][key]['final'] for r in subset])
            del v['repairs'],v['recovered']
            scores[group][key] = v
    return scores


if __name__ == '__main__':
    root = Path(sys.argv[1])
    dest = root / 'density'
    dest.mkdir(exist_ok=False)
    configs = {}
    for p in (9, 15):
        gs = [graph(i, p) for i in range(4)]
        configs[p] = (gs,[Space(g, True) for g in gs])
    rows = []
    with (dest/'results.jsonl').open('w') as f:
        for line in (root/'variety/subjects.jsonl').read_text().splitlines():
            r = run(json.loads(line), configs)
            rows.append(r)
            print(json.dumps(r,separators=(',', ':')), file=f, flush=True)
    scores = summary(rows)
    print(scores)
    (dest/'scores.json').write_text(json.dumps(scores, indent=2)+'\n')
