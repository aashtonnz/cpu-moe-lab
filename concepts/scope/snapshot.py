"""Compact table of the measured outcomes in the downloadable explorer."""
import json
from pathlib import Path
import sys


def snapshot(root):
    columns = 'correct wrong withheld balanced_pct changed kept exact perfect resolved exceptions passed bypass'.split()
    out = dict(columns=columns)
    for folder in ('run','repeat'):
        scores = json.loads((root/folder/'scores.json').read_text())
        data = {}
        for g,group in scores.items():
            data[g] = dict(subjects=group['subjects'])
            for b,methods in group.items():
                if not b.isdigit():
                    continue
                data[g][b] = {}
                for name,p in methods.items():
                    v = dict(**p,withheld=p['unknown']+p['blocked'],balanced_pct=round(100*p['balanced'],3))
                    data[g][b][name] = [v[k] for k in columns]
        out[folder] = data
    return out


if __name__=='__main__':
    print(json.dumps(snapshot(Path(sys.argv[1])),separators=(',',':')))
