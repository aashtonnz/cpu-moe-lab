"""T-77. New subjects and one consistency check per subject."""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys

from matched import replay
from study75 import KINDS, evaluate, init, measure, neutral, subjects, Table, totals


def choose(fixed, grow):
    # For a nonempty test graph the fixed solver emits B iff no family survives.
    return 'grow' if fixed['blocked'] else 'fixed'


def combine(case, row):
    full = replay(case, row)['scores']['full']
    old = row['points']['128']
    source = choose(full['fixed'], full['grow'])
    test = Table(neutral(case['test']))
    yes, ex = (set(map(tuple, case['test'][k])) for k in ('yes','exceptions'))
    gold = ''.join('Y' if p in yes else 'N' for p in test.yes)
    flags = [p in ex for p in test.yes]
    def scored(v):
        return dict(**measure(v['predictions'], gold, flags, old['fixed']['predictions'], v['exact']),
                    attempts=v['attempts'], declined=v['declined'])
    return dict(source=source, fixed_full=scored(full['fixed']), combined=scored(full[source]),
                **{m:scored(v) for m,v in old.items()})


def run_one(case):
    row = json.loads(json.dumps(evaluate(case)))
    row['transfer'] = combine(case, row)
    return row


def summarize(rows):
    scores = {}
    for k in KINDS:
        group = [r['transfer'] for r in rows if r['group']==k]
        scores[k] = dict(switches=sum(x['source']=='grow' for x in group),
                         scores={m:totals([x[m] for x in group]) for m in group[0] if m!='source'})
    return scores


def run(root):
    root.mkdir(parents=True, exist_ok=False)
    cases = list(subjects(Path(__file__).with_name('transfer.sha256').read_bytes()))
    with (root/'subjects.jsonl').open('w') as f:
        for case in cases:
            print(json.dumps(case,separators=(',',':')), file=f)
    rows = []
    with ProcessPoolExecutor(max_workers=3,initializer=init) as pool, (root/'results.jsonl').open('w') as f:
        for row in pool.map(run_one, cases):
            print(json.dumps(row,separators=(',',':')), file=f, flush=True)
            rows.append(row)
    results = summarize(rows)
    (root/'scores.json').write_text(json.dumps(results,separators=(',',':'))+'\n')
    for k,v in results.items():
        print(k,v['switches'],v['scores']['combined'])


if __name__ == '__main__':
    run(Path(sys.argv[1]))
