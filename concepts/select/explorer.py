"""Extract small, auditable exhibits from the saved trials for the offline page."""
from collections import Counter
import json
from pathlib import Path
import sys

from study75 import totals
from study84 import BUDGETS, DRAWS, METHODS, GROUPS

EXAMPLES = ('open-02','rare-09')


def exhibit(case,row,b,i):
    scores = row['points'][str(b)]
    dag = scores['replay']['model']['model']
    order = [k for k in case['variables'] if k in dag['features']]
    assert sorted(order)==dag['features']
    answered = [(int(x,16),y) for x,y in row['evidence'] if y is not None]
    answered += [(int(q['actual'],16),q['answer']) for q in row['records']['adaptive']['trace'][:b]
                 if q['answer'] is not None]
    cells = ['']*(1<<len(order))
    for x,y in answered:
        index = sum((x>>k&1)<<j for j,k in enumerate(order))
        if 'NY'[y] not in cells[index]:
            cells[index] += 'NY'[y]
    chosen = row['use'][i]
    p = scores['replay' if chosen else 'adaptive']
    return dict(features=[case['variables'].index(k) for k in order],cells=cells,use=chosen,
                right=p['tp']+p['tn'],wrong=p['fp']+p['fn'],withheld=p['unknown']+p['blocked'],
                exact=p['exact'],mode=scores['adaptive']['model']['kind'])


def snapshot(root):
    data = dict(examples={},groups={},columns='right wrong withheld exact closed total passed alternatives perfect'.split())
    for draw in (*DRAWS,'trial'):
        with (root/draw/'results.jsonl').open() as f:
            rows = list(map(json.loads,f))
        scores = json.loads((root/draw/'scores.json').read_text())
        if draw=='trial':
            with (root/draw/'subjects.jsonl').open() as f:
                for case,row in zip(map(json.loads,f),rows,strict=True):
                    if row['name'] in EXAMPLES:
                        data['examples'][row['name']] = {str(b):exhibit(case,row,b,i) for i,b in enumerate(BUDGETS)}
        group = data['groups'][draw] = {}
        for g in dict.fromkeys([r['group'] for r in rows]+['structured','other','original204','all']+(['full'] if draw=='trial' else [])):
            sub = [r for r in rows if r['group'] in GROUPS.get(g,[g])]
            if g=='original204':
                sub = [r for r in rows if r['group']!='rare' and not r['group'].startswith('table')]
            if g=='full':
                sub = rows
            item = group[g] = dict(n=len(sub))
            for i,b in enumerate(map(str,BUDGETS)):
                v = item[b] = dict(modes=dict(Counter(r['points'][b]['adaptive']['model']['kind'] for r in sub)))
                for m in (*METHODS,'chosen') if draw=='trial' else METHODS:
                    values = [r['points'][b][('replay' if r['use'][i] else 'adaptive') if m=='chosen' else m] for r in sub]
                    p = totals(values)
                    if g in scores:
                        for k in ('correct','wrong','exact','resolved','exceptions','passed','bypass','perfect'):
                            assert p[k]==scores[g][b][m][k]
                    v[m] = [p['correct'],p['wrong'],p['unknown']+p['blocked'],p['exact'],p['resolved'],
                            p['exceptions'],p['passed'],p['bypass'],p['perfect']]
                if draw=='trial':
                    v['swaps'] = sum(r['use'][i] for r in sub)
    return data


if __name__=='__main__':
    print(json.dumps(snapshot(Path(sys.argv[1])),separators=(',',':')))
