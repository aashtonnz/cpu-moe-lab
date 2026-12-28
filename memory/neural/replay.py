"""Verify frozen source hashes and replay the archived experiments without writing results."""
import hashlib
import importlib.util
import json
from pathlib import Path

from evaluate import gold, methods, score, summarize


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
RUN = ROOT / 'stage2-runs/neural'


def verify(folder, renamed):
    for line in (folder/'locked.sha256').read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        path = renamed.get(name, ROOT/name)
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f'Frozen input changed: {path}')


def replay(folder, snapshot, cases):
    spec = importlib.util.spec_from_file_location('snapshot', snapshot)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    readers = methods(module.Reader(folder))
    source = json.loads((HERE/cases).read_text())
    saved = json.loads((folder/'answers.json').read_text())
    summary = json.loads((folder/'summary.json').read_text())
    for i,(row,record) in enumerate(zip(source,saved,strict=True)):
        ref = gold(row)
        if any(record[k]!=v for k,v in row.items()):
            raise ValueError(f'Case changed at {i}')
        for name, predict in readers.items():
            result = predict(row['rules'],row['question'])
            new = dict(**result,**score(row,result,ref))
            old = {k:v for k,v in record[name].items() if k!='us'}
            if json.loads(json.dumps(new)) != old:
                raise ValueError(f'Replay differs at {folder} row {i}, {name}')
    for name in readers:
        if summarize(saved,name)!=summary[name]:
            raise ValueError(f'Summary differs in {folder} for {name}')
    print(f'{folder.relative_to(ROOT)} passed {len(saved)} cases across {len(readers)} methods')


if __name__=='__main__':
    first = RUN/'original-reader.py'
    second = RUN/'v2/locked-reader.py'
    verify(RUN,{'memory/neural/reader.py':first,'memory/neural/train.py':RUN/'original-train.py'})
    verify(RUN/'v2',{'memory/neural/reader.py':second})
    replay(RUN,first,'independent.json')
    replay(RUN/'v1-repeat',first,'second.json')
    replay(RUN/'v1-newchecks',second,'second.json')
    replay(RUN/'v2',second,'second.json')
    replay(RUN/'delivery',HERE/'reader.py','second.json')
