"""Create a stand-alone, offline viewer from recorded T-67 predictions."""
import json
import sys
from pathlib import Path


def read(path):
    return map(json.loads, path.read_text().splitlines())


def build(root):
    rows = []
    for case, result in zip(read(root/'subjects.jsonl'), read(root/'results.jsonl'), strict=True):
        if case['name'] != result['name']:
            raise ValueError('Case order')
        test = case['test']
        pairs = [[a,b] for a in range(16) for b in range(16) if a!=b]
        gold = ''.join('Y' if p in test['yes'] else 'N' for p in pairs)
        exc = [pairs.index(pair) for pair in test['exceptions']]
        methods = {}
        for m, rec in result['methods'].items():
            methods[m] = {k:[p['questions'],p['left'],p['predictions'],
                             sum(i>0 for i,_,_ in rec['log'][:p['questions']])]
                          for k,p in rec['points'].items()}
        rows.append(dict(name=case['name'],gold=gold,exc=exc,methods=methods))
    payload = json.dumps(rows, separators=(',', ':')).replace('<', r'\u003c')
    return Path(__file__).with_name('viewer.html').read_text().replace('__ROWS__', payload)


if __name__ == '__main__':
    Path(sys.argv[2]).write_text(build(Path(sys.argv[1])))
