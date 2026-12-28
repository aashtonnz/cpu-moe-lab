"""Repeat the same trial with additional evidence checks."""
import argparse
import json
from pathlib import Path

from trial import Reader,run,validate_data,METHODS
from evidence import evaluate

COMPARISONS=tuple(k for m in METHODS[1:] for k in (m,'checked_'+m))


class Checked:
    def __init__(self,folder):
        self.reader=Reader(folder)

    def predict(self,*args):
        return evaluate(self.reader,*args)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('folder',type=Path)
    ap.add_argument('cases',type=Path)
    ap.add_argument('output',type=Path)
    a=ap.parse_args()
    groups=json.loads(a.cases.read_text())
    validate_data(groups)
    reader=Checked(a.folder)
    summary={}
    a.output.mkdir(parents=True,exist_ok=False)
    for method in COMPARISONS:
        rows,summary[method]=run(reader,groups,method)
        (a.output/(method+'.json')).write_text(json.dumps(rows)+'\n')
        print(method,summary[method],flush=True)
    (a.output/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
