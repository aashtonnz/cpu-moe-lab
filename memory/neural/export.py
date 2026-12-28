"""Bundle a live offline reader. No training examples or test outputs are required."""
import argparse
import base64
import json
import numpy as np
from reader import HERE, Reader, OP_MIN, ROLE_MIN, VAGUE, UNSUPPORTED, UNRESOLVED
from pathlib import Path


def export(folder, target):
    reader=Reader(folder)
    args=dict(vocab=reader.vocab, weights={name:base64.b64encode(v.astype('<f4').tobytes()).decode()
                                        for name,v in reader.w.items()},
              ops=json.loads((folder/'model.json').read_text())['ops'],
              op_min=OP_MIN, role_min=ROLE_MIN, vague=sorted(VAGUE), unsupported=sorted(UNSUPPORTED),
              unresolved=UNRESOLVED)
    template=(HERE/'live.html').read_text()
    script=(HERE/'live.js').read_text()
    target.write_text(template.replace('/*RUNTIME*/',script.replace('__PARAMS__',json.dumps(args))))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('target',type=Path)
    a=p.parse_args()
    export(a.folder,a.target)
