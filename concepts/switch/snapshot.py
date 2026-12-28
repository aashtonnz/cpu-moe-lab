"""Small summary for the offline demo and the repository."""
import json
from pathlib import Path
import sys

from study80 import totals, NOVEL


def snapshot(root):
    out = {}
    for name in ('run','branch'):
        path = root/name
        obj = json.loads((path/'scores.json').read_text())
        with (path/'results.jsonl').open() as f:
            rows = list(map(json.loads,f))
        found = [r for r in rows if r['group'] in NOVEL and r['records']['active']['first'] is not None]
        obj['detected'] = {'subjects':len(found),'48':{m:totals([r['points']['48'][m] for r in found])
                                                     for m in found[0]['points']['48']}}
        groups = {}
        for g,summary in obj.items():
            groups[g] = {'subjects':summary['subjects']}
            for b,methods in summary.items():
                if not b.isdigit():
                    continue
                groups[g][b] = {m:[v['correct'],v['wrong'],v['unknown']+v['blocked'],
                                    round(v['balanced']*100,3),v.get('switches'),v['resolved'],
                                    v['exceptions'],v['exact']] for m,v in methods.items()}
        out[name] = groups
    return dict(columns='correct wrong withheld balanced_pct switches exceptions_caught exceptions exact'.split(),**out)


if __name__=='__main__':
    print(json.dumps(snapshot(Path(sys.argv[1])),separators=(',',':')))
