"""Reconcile the frozen summaries and compare three scopes of abstention on T-70."""
from collections import Counter
import json
from pathlib import Path
import sys

from reason import Table
from learn import ONES, RULES
from design import paths
from study69 import graph, neutral, oracle
import challenge


def scopes(case, record, fixed):
    tables = [Table(neutral(case['train'])),*fixed]
    roots = ONES
    for _, p, answer in record['initial']:
        if answer:
            roots &= tables[0].yes[tuple(p)]
    for q in record['history']:
        if q['answer'] is True:
            roots &= (paths(q['code']) if q['source']=='small'
                      else tables[q['source']].yes[tuple(q['pair'])])
    check = record['checks']['sparse']
    initial_roots = roots
    if check['truth']:
        roots &= Table(challenge.construct(record['rule'])).yes[0,1]
    # Test objects and labels only enter after selecting the surviving main paths.
    test = Table(neutral(case['test']))
    gold = set(map(tuple,case['test']['yes']))
    root = 1 << RULES.index(tuple(record['rule'][1]))
    guess = oracle(record['rule'][0],record['rule'][1:])
    g = neutral(case['test'])
    predictions = {p:guess(g,p) for p in test.yes}
    if {p for p,y in predictions.items() if (p in gold)!=y} != set(map(tuple,record['wrong'])):
        raise ValueError('Original predictions differ')
    if not roots & (1<<RULES.index(tuple(case['rules'][0]))):
        raise ValueError('True necessary path eliminated')
    out = {}
    for mode in ['reliable','declines']:
        missing = mode=='declines' and record['decline']
        disputed = not missing and check['truth'] != check['predicted']
        available = initial_roots if missing else roots
        out[mode] = {}
        for rule in ('block','veto','roots','require_reply'):
            counts = Counter(correct=0,wrong=0,unknown=0,positive_correct=0)
            for p,y in predictions.items():
                if not disputed and not (rule=='require_reply' and missing):
                    release = True
                elif rule=='veto':
                    release = y==bool(test.yes[p]&root)
                elif rule in ('roots','require_reply'):
                    release = bool(available) and not (test.yes[p] & available) and not y
                else:
                    release = False
                if not release:
                    counts['unknown']+=1
                elif y==(p in gold):
                    counts['correct']+=1
                    counts['positive_correct']+=int(y)
                else:
                    counts['wrong']+=1
            out[mode][rule] = dict(counts)
    return dict(name=case['name'],kind=case['kind'],roots_when_available=roots.bit_count(),methods=out)


def run(root):
    raw = root/'challenge'
    out = root/'diagnosis'
    out.mkdir(exist_ok=True)
    cases = list(map(json.loads,(raw/'subjects.jsonl').read_text().splitlines()))
    records = list(map(json.loads,(raw/'results.jsonl').read_text().splitlines()))
    revised = challenge.summarize(records)
    if revised!=json.loads((raw/'scores.json').read_text()):
        raise ValueError('Frozen summary mismatch')
    # challenge.summarize uses "declines" for both the schedule count and a method map.
    for k,v in revised.items():
        v['decline_count'] = sum(r['decline'] for r in records if 'checks' in r and
                                k in (r['kind'], 'covered' if r['kind'] in challenge.KINDS[:2] else 'beyond'))
    (out/'reconciled.json').write_text(json.dumps(revised,indent=2)+'\n')
    fixed = [Table(graph(i,15)) for i in range(4)]
    rows = []
    for c,r in zip(cases,records,strict=True):
        if c['name']!=r['name']:
            raise ValueError('Wrong order')
        if 'checks' in r:
            rows.append(scopes(c,r,fixed))
    (out/'results.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
    summary = {}
    for k,group in [('covered',challenge.KINDS[:2]),('beyond',challenge.KINDS[2:])]:
        items = [r for r in rows if r['kind'] in group]
        summary[k] = {}
        for condition in ('reliable','declines'):
            summary[k][condition] = {}
            for policy in ('block','veto','roots','require_reply'):
                parts = [r['methods'][condition][policy] for r in items]
                summary[k][condition][policy] = {f:sum(p[f] for p in parts) for f in parts[0]}
            check = summary[k][condition]['block']
            original = revised[k][condition]['sparse']
            if (check['wrong'],check['correct'])!=(original['wrong_released'],original['correct_released']):
                raise ValueError('Blocking differs')
    (out/'scores.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(summary)


if __name__=='__main__':
    run(Path(sys.argv[1]))
