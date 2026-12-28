"""Replay a stricter restriction on the same known cases. No fresh benchmark."""
from source_trial import Supported
from scope import restrict
from trial import run,validate_data
import json
from pathlib import Path
import argparse


class Simulator(Supported):
    def predict(self,text,title,original,method):
        result=super().predict(text,title,original,method)
        return restrict(result,original)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('cases',type=Path)
    p.add_argument('out',type=Path)
    args=p.parse_args()
    data=json.loads(args.cases.read_text())
    validate_data(data)
    net=Simulator(args.folder)
    args.out.mkdir(exist_ok=False,parents=True)
    rows,summary=run(net,data,'separate')
    (args.out/'separate.json').write_text(json.dumps(rows)+'\n')
    (args.out/'summary.json').write_text(json.dumps({'separate':summary},indent=2)+'\n')
    print(summary)
