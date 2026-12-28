"""Separate, post-design stress test of the frozen planner on the same traps."""
from pathlib import Path
import json
import os
import subprocess
import sys
from measure import MODEL,hashfile,BIN,CAP,prompts,route
from handoff_score import decode
from challenge import test_traps


def probe(folder,models=None):
    traps=test_traps()
    texts=[r[k] for r in traps for k in ('original','changed')]
    req=folder/'stress.in'
    tsv=folder/'stress.tsv'
    if models is not None:
        model=models/MODEL['filename']
        assert hashfile(model)==MODEL['sha256'] and not tsv.exists()
        req.write_bytes(prompts(texts))
        with (folder/'stress.log').open('xb') as log:
            subprocess.run([BIN,model,req,tsv,str(CAP)],stderr=log,check=True,
                           env=dict(os.environ,OMP_NUM_THREADS='4'))
    if req.exists():
        assert req.read_bytes()==prompts(texts)
    calls=decode(tsv,texts)
    for i,t in enumerate(texts):
        r=traps[i//2]
        p=calls.get((i,'plan'))
        choice=p['text'] if p and p['stop']=='eog' else ''
        key,result=route(t,choice)
        a=calls[i,'answer']
        r['change_check' if i%2 else 'base_check']=dict(proposal=choice,call=key,answer=result,
            fallback=a['text'] if a['stop']=='eog' else None)
    return traps


if __name__=='__main__':
    print(json.dumps(probe(*map(Path,sys.argv[1:])),indent=2,ensure_ascii=False))
