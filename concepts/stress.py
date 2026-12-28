"""Deliberate model misspecification on previously seen graph structures."""
import argparse
import json
from math import comb
from pathlib import Path

from expand import Library, ask
from reason import Graph


def miss(n, errors, budget):
    k = min(budget, n)
    return comb(n - errors, k) / comb(n, k)


def run(row, kind):
    path = (1, 2, 3, 1) if kind == 'four' else tuple(row['paths'][0])
    a, b = (Graph.read(row[s]) for s in ('train', 'test'))
    train, test = (Library(g, 0, 'expanded') for g in (a, b))

    def label(g, pair):
        return bool(g.paths(path, pair)) != (kind == 'negate')

    states, trace = ask(train, lambda p: label(a, p))
    mask = states[-1]
    unused = set(train.yes) - {q['pair'] for q in trace}
    full = train.learn((p, label(a, p)) for p in train.yes)
    disagreements = []
    if mask:
        for p in sorted(unused):
            pred = train.predict(mask, p)
            assert pred in ('yes', 'no')
            if (pred == 'yes') != label(a, p):
                disagreements.append(p)
    assert full == (0 if disagreements else mask)
    outcomes = dict(correct=0, wrong=0, conflict=0, unknown=0)
    positives = 0
    for p in test.yes:
        gold = label(b, p)
        positives += int(gold)
        pred = test.predict(mask, p)
        if pred in ('yes', 'no'):
            pred = 'correct' if (pred == 'yes') == gold else 'wrong'
        outcomes[pred] += 1
    return dict(domain=row['domain'], kind=kind, trace=trace, positives=positives,
                remaining=len(unused), contradictions=disagreements, left=mask.bit_count(),
                exhaustive=full.bit_count(), **outcomes, keep={
                    str(k): miss(len(unused), len(disagreements), k) if mask else 0
                    for k in (0, 5, 20)
                } | {'all': int(bool(full))})


def summarize(rows):
    return {k: {m: round(sum(r[m] * r['keep'][k] for r in rows), 3)
                for m in ('correct', 'wrong', 'unknown')} for k in ('0', '5', '20', 'all')}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cases', type=Path)
    ap.add_argument('out', type=Path)
    args = ap.parse_args()
    cases = json.loads(args.cases.read_text())
    rows = [run(r, k) for k in ('four', 'negate') for r in cases]
    args.out.mkdir(parents=True, exist_ok=False)
    for r in rows:
        print(r['kind'], r['domain'], r['positives'], r['left'], len(r['contradictions']),
              r['remaining'], r['wrong'], r['unknown'], r['conflict'])
    print(summarize(rows))
    for name, obj in [('results', rows), ('summary', summarize(rows))]:
        (args.out / (name + '.json')).write_text(json.dumps(obj, indent=2) + '\n')
