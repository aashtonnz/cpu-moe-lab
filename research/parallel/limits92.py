"""Post-run check of what a perfect 384-token predictor could cover."""
from score import load,GROUPS,cases
from pathlib import Path
import json
import sys
import numpy as np


def fewest(ids,cap,vocab):
    # Rounds start at position 1. At the length limit the last token
    # is always emitted from the previous row, without another decode.
    end=len(ids)-int(cap)
    f=[0]*(end+1)
    for b in range(end-1,0,-1):
        f[b]=1+f[b+1]
        for k in range(1,min(3,end-b-1)+1):
            if ids[b+k] not in vocab:
                break
            f[b]=min(f[b],1+f[b+1+k])
    return f[1]


def audit(records,vocab):
    out={}
    for group in GROUPS:
        ids=[i for i,(g,_) in enumerate(cases()) if group in ('all',g)]
        serial=[records[i,'S'] for i in ids]
        learned=[records[i,'L'] for i in ids]
        total=sum(len(r['rounds']) for r in serial)
        floor=sum(fewest(r['ids'],r['stop']=='cap',vocab) for r in serial)
        out[group]=dict(tokens=sum(len(r['ids']) for r in serial),
                        in_vocab=sum(t in vocab for r in serial for t in r['ids']),
                        serial=total,learned=sum(len(r['rounds']) for r in learned),
                        best_vocab=floor,best_any=sum(fewest(r['ids'],r['stop']=='cap',range(200000)) for r in serial))
    return out


if __name__=='__main__':
    folder,tokenizer=map(Path,sys.argv[1:])
    print(json.dumps(audit(load(folder,tokenizer),set(np.fromfile(folder/'heads.bin','<i4',384))),indent=2))
