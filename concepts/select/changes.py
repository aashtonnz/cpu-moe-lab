"""Count new mistakes separately from the mistakes that a switch fixes."""
from collections import Counter
from itertools import permutations
import json
from pathlib import Path
import sys
from study84 import BUDGETS


def changes(root):
    folder = root/'trial'
    out = {}
    with (folder/'results.jsonl').open() as rf,(folder/'subjects.jsonl').open() as sf:
        for line,subject in zip(rf,sf,strict=True):
            r,c = json.loads(line),json.loads(subject)
            assert r['name']==c['name']
            yes = {tuple(pair) for pair in c['test']['yes']}
            gold = ''.join('Y' if p in yes else 'N' for p in permutations(range(16),2))
            for i,b in enumerate(map(str,BUDGETS)):
                summary = out.setdefault(b,Counter())
                if not r['use'][i]:
                    continue
                summary['selected']+=1
                a,d = (r['points'][b][k]['predictions'] for k in ('adaptive','replay'))
                assert set(d)<=set('YN')
                for x,y,z in zip(a,d,gold,strict=True):
                    if x!=y:
                        old = 'withheld' if x in '?B' else 'right' if x==z else 'wrong'
                        summary[old+('_to_right' if y==z else '_to_wrong')]+=1
    return out


if __name__=='__main__':
    print(json.dumps(changes(Path(sys.argv[1])),indent=2))
