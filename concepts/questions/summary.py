"""Export a compact comparison including the two separate harder groups."""
from pathlib import Path
import json
import sys
from statistics import median
from study78 import KINDS, BUDGETS, totals


def summary(path):
    with (path/'results.jsonl').open() as f:
        rows = list(map(json.loads,f))
    out = {}
    for g in (*KINDS,'three_routes','two_vetoes'):
        sub = [r for r in rows if r['group']==g or r['name'].startswith(g+'-')]
        ms = {k:round(median(r['ms'][k] for r in sub),1) for k in rows[0]['ms']}
        out[g] = dict(subjects=len(sub),opening=sum(len(r['evidence']) for r in sub),median_ms=ms)
        for b in map(str,BUDGETS):
            scores = {}
            for m in rows[0]['points'][b]:
                p = totals([r['points'][b][m] for r in sub])
                scores[m] = [p['correct'],p['wrong'],p['unknown']+p['blocked'],p['resolved'],p['exceptions'],
                             round(p['balanced']*100,3),p['perfect'],p['exact'],p['attempts'],p['declined']]
            out[g][b] = scores
    return out


if __name__=='__main__':
    root=Path(sys.argv[1])
    cols='correct wrong withheld exceptions_resolved exceptions balanced_pct perfect exact attempts declined'.split()
    scores=dict(columns=cols,run=summary(root/'run'),probe=summary(root/'probe'))
    print(json.dumps(scores,separators=(',',':')))
