"""Show distinct answers per request, with no method or timing information."""
from pathlib import Path
import sys
import json
import hashlib
from jobs94 import cases,jobs


def key(i,raw):
    return hashlib.sha256(f'work94/{i}/'.encode()+raw).hexdigest()[:9]


def blind(d,prev=None):
    inputs={k:i for k,i,*_ in jobs()}
    seen=set() if prev is None else {s.split('\t')[0] for s in prev.read_text().splitlines()}
    entries={}
    for line in (d/'trace.jsonl').read_text().splitlines():
        row=json.loads(line)
        i=inputs[row['tag']]
        if i<0: continue
        raw=bytes.fromhex(row['line'].split('\t')[5])
        k=key(i,raw)
        if k not in seen:
            entries[i,k]=raw.decode('utf8',errors='replace')
    for (i,k),text in sorted(entries.items()):
        print(i,k,repr(text))


if __name__=='__main__':
    blind(*map(Path,sys.argv[1:]))
