"""Post-study diagnostic. Reselect solely from training records and compare equal counts."""
import json
from pathlib import Path
import sys

from logic import infer
from matched import replay
from study75 import KINDS, totals


def audit(root):
    data = []
    with (root/'subjects.jsonl').open() as a, (root/'results.jsonl').open() as b:
        for case, row in zip(map(json.loads,a), map(json.loads,b), strict=True):
            log = [(int(x,16), y) for x,y in row['evidence']]
            n = row['points']['128']['fixed']['attempts']
            def select(limit):
                seq = [(int(q['actual'],16),q['answer']) for q in row['trace'][:limit]]
                return 'fixed' if infer(log+seq) else 'grow'
            full, short = select(128), select(n)
            assert full == row['transfer']['source']
            scores = replay(case, row)['scores']
            assert scores['full'][full]['predictions'] == row['transfer']['combined']['predictions']
            assert scores['short'][short]['declined'] == scores['old']['fixed']['declined']
            data.append((case['group'], short, scores['short'][short]))
    assert len(data)==96
    return {k:dict(switches=sum(g==k and m=='grow' for g,m,_ in data),
                   scores=totals([p for g,m,p in data if k==g])) for k in KINDS}


if __name__ == '__main__':
    results = audit(Path(sys.argv[1]))
    for k,v in results.items():
        s = v['scores']
        print(k,v['switches'],s['attempts'],s['balanced'],s['correct'],s['wrong'],s['unknown']+s['blocked'])
    Path(sys.argv[2]).write_text(json.dumps(results,separators=(',',':'))+'\n')
