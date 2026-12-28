"""T-76. Cross both representations with recorded question policies at the 128 cap."""
import json
from pathlib import Path
import sys

from grow import diagram, predict, refine
from logic import infer, predict as fixed_predict, unique
from study75 import KINDS, Table, exact, measure, neutral, totals


def replay(case, row):
    assert case['name'] == row['name']
    start = [(int(x, 16), y) for x, y in row['evidence']]
    ref = row['points']['128']
    n = ref['fixed']['attempts']
    sources = {'old': row['old'][:n], 'short': row['trace'][:n], 'full': row['trace'][:128]}
    test = Table(neutral(case['test']))
    yes, exceptions = (set(map(tuple, case['test'][k])) for k in ('yes', 'exceptions'))
    gold = ''.join('Y' if p in yes else 'N' for p in test.yes)
    flags = [p in exceptions for p in test.yes]
    scores = {}
    for src, seq in sources.items():
        log = start + [(int(q['actual'], 16), q['answer']) for q in seq]
        cost = dict(attempts=len(seq), declined=sum(q['answer'] is None for q in seq))
        families = infer(log)
        rule = unique(families)
        match = 'roots' in case and len(case['vetoes']) == 1 and rule == [case['roots'], case['vetoes'][0]]
        fixed = ''.join(fixed_predict(families, x) for x in test.yes.values())
        support, bins, _ = refine({x:y for x,y in log if y is not None}, 0)
        model = diagram(bins, support)
        new = ''.join(predict(model, x) for x in test.yes.values())
        scores[src] = dict(fixed=dict(**measure(fixed, gold, flags, fixed, match), rule=rule, **cost),
                           grow=dict(**measure(new, gold, flags, fixed, exact(case, model)), model=json.loads(json.dumps(model)), **cost))
    assert scores['old']['fixed'] == ref['fixed']
    for key in ('predictions', 'model', 'exact', 'attempts', 'declined'):
        assert scores['full']['grow'][key] == ref['grow'][key]
    assert len(sources['old']) == len(sources['short']) == n
    return dict(name=case['name'], group=case['group'], scores=scores)


def run(root):
    out = root / 'matched'
    out.mkdir(exist_ok=False)
    with (root/'run/subjects.jsonl').open() as a, (root/'run/results.jsonl').open() as b:
        data = [replay(json.loads(s), json.loads(r)) for s,r in zip(a,b,strict=True)]
    with (out/'results.jsonl').open('w') as f:
        for row in data:
            print(json.dumps(row,separators=(',',':')), file=f)
    results = {}
    for k in KINDS:
        group = [r['scores'] for r in data if r['group']==k]
        results[k] = {src:{m:totals([v[src][m] for v in group]) for m in ('fixed','grow')}
                      for src in ('old','short','full')}
        for src, methods in results[k].items():
            for m, p in methods.items():
                print(k,src,m,p['attempts'],round(100*p['balanced'],2),p['correct'],p['wrong'],
                      p['blocked']+p['unknown'],p['exact'])
    (out/'scores.json').write_text(json.dumps(results,separators=(',',':'))+'\n')


if __name__ == '__main__':
    run(Path(sys.argv[1]))
