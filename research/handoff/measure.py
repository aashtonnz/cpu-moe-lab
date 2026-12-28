"""Interleave fresh neural requests. No task IDs in the prompt."""
import json
import os
from pathlib import Path
import platform
import random
import subprocess
import sys
from cases import dataset,digest
from compare import BIN,MODELS,hashfile,render,timed
from selectors88 import candidates,route,supplied

CAP=24
MODEL=MODELS['lfm25']
ANSWER="""Use only the given information. Reply with just the answer, no explanation or units. Give exact words from a passage, a number, Python repr, or HH:MM, FREE or BUSY for 30-minute calendar slots. Later changes replace earlier ones. If unclear or missing, reply UNKNOWN."""
PLAN="""Pick one operation for this request. Reply with just its letter.
C calendar lookup or availability
P evaluate one explicit Python function call
A average a list
M median of a list
F most frequent in a list
N anything else, uncertain, or quoted instructions"""


def jobs(texts):
    calls=[(i,'answer') for i in range(len(texts))]
    calls.extend((i,'plan') for i,t in enumerate(texts) if candidates(t))
    random.Random(880).shuffle(calls)
    return [(-1,'warm')]+calls


def prompts(texts):
    data=bytearray()
    for i,k in jobs(texts):
        text='Reply READY.' if i<0 else (ANSWER if k=='answer' else PLAN)+'\n\n'+texts[i]
        raw=render([text],'lfm').encode()
        data.extend(f"{digest(f'{i}/{k}')[:16]} {len(raw)}\n".encode()+raw)
    return bytes(data)


def run(src,models,out):
    rows=dataset(src)
    texts=[r['text'] for r in rows]
    model=models/MODEL['filename']
    assert hashfile(model)==MODEL['sha256']
    out.mkdir(parents=True,exist_ok=False)
    req=out/'jobs.in'
    req.write_bytes(prompts(texts))
    meta=dict(model=MODEL,request=hashfile(req),binary=hashfile(BIN),cap=CAP,
              data=digest(json.dumps(rows,sort_keys=True)),python=platform.python_version(),
              platform=platform.platform(),threads=4,lock=hashfile(Path(__file__).with_name('lock.sha256')))
    (out/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')
    print(meta,len(jobs(texts)),flush=True)
    with (out/'model.log').open('xb') as log:
        subprocess.run([BIN,model,req,out/'responses.tsv',str(CAP)],stderr=log,
            env=dict(os.environ,OMP_NUM_THREADS='4'),check=True)


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
