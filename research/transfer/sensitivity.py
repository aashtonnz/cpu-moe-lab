"""Exploratory sensitivity to one changed review and to ignoring reasons."""
from pathlib import Path
import json
import sys
from data93 import HERE
from score93 import paths,grade,gradebook,summarize,LIVE,ALL


def check(rows,book):
    def stats(d):
        return summarize(grade(rows,d))
    trials=[]
    for k,(v,msg) in book.items():
        other=book.copy()
        other[k]=(1-v,msg)
        trials.append(stats(other))
    base=stats(book)
    # No change to the opening answer or stop rule.
    relaxed=stats({k:(1,'Reason ignored') for k in book})
    out={}
    for m in ALL:
        runs=[r['groups']['all'][m] for r in trials]
        out[m]={}
        for field in ['pairs','full']:
            values=[x[field] for x in runs]
            out[m][field]=dict(actual=base['groups']['all'][m][field],
                               one_change=[min(values),max(values)],
                               ignore_reason=relaxed['groups']['all'][m][field])
    return dict(changes=len(trials),advance_count=sum(s['advance'] for s in trials),
                advance_ignoring_reasons=relaxed['advance'],methods=out)


if __name__=='__main__':
    rows=paths(*map(Path,sys.argv[1:]))
    print(json.dumps(check(rows,gradebook(HERE/'decisions.tsv',rows)),indent=2))
