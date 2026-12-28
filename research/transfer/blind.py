"""Print only the task, its reasoning rubric and distinct proposed answers."""
from data93 import pairs
import hashlib
from pathlib import Path
import sys


def key(i,raw):
    return hashlib.sha256(f'transfer93/{i}/'.encode()+raw).hexdigest()[:10]


def unique(folder):
    grouped={}
    for row in (folder/'trace.tsv').read_text().splitlines():
        a=row.split('\t')
        i=int(a[0])
        if i<0: continue
        raw=bytes.fromhex(a[11])
        grouped.setdefault(i,{})[key(i,raw)]=raw.decode('utf8',errors='replace')
    return grouped


def show(folder,previous=None):
    seen=set() if previous is None else {r.split('\t')[0] for r in previous.read_text().splitlines()}
    tests=pairs('test')
    for i,options in sorted(unique(folder).items()):
        fresh=sorted(set(options)-seen)
        if not fresh: continue
        s,_,(group,rubric)=tests[i]
        print(i,s,'—',rubric)
        for k in fresh: print(k,repr(options[k]))


if __name__=='__main__':
    show(*map(Path,sys.argv[1:]))
