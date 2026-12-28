"""Interleaved local generation. No grading instructions or keys in model inputs."""
import hashlib
import json
import os
from pathlib import Path
import random
import subprocess
import sys
from cases91 import cases
from prompts import render

HERE=Path(__file__).resolve().parent
MODEL='Qwen3-4B-Instruct-2507-Q4_K_M.gguf'
SHA='3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597'
EXE=Path('build-stage2/out/span-writer')
CAP=144
METHODS=('direct','plan')
BASE='Use only the notes below. Give the requested prose without headings, citations or commentary. '
DIRECT='Write the response in full. You may reuse relevant sentences when the request permits.'
PLAN='When reusing a whole note, output its code (e.g. @B) instead. Each code expands to that sentence including punctuation. Write any new text normally. Separate sentences with spaces.'


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def jobs():
    rows=cases()
    order=[(i,m) for i in range(len(rows)) for m in METHODS]
    random.Random(9101).shuffle(order)
    yield 'warm',-1,'direct',['warm']*4,render(['Reply READY.'],'large')
    for i,m in order:
        r=rows[i]
        notes=r['notes']
        lines='\n'.join(f'{k}. {n}' for k,n in zip('ABCD',notes))
        prompt=BASE+(PLAN if m=='plan' else DIRECT)+'\n\n'+lines+'\n\n'+r['question']
        tag=hashlib.sha256(f'91/{i}/{m}'.encode()).hexdigest()[:16]
        yield tag,i,m,notes,render([prompt],'large')


def stream():
    data=bytearray()
    for tag,i,m,notes,p in jobs():
        assert all('\n' not in s and '@' not in s for s in notes)
        data.extend(f'{tag} {int(m=="plan")} {len(p.encode())}\n'.encode())
        data.extend(('\n'.join(notes)+'\n'+p).encode())
    return bytes(data)


def run(models,out):
    assert sha(models/MODEL)==SHA
    out.mkdir(parents=True,exist_ok=False)
    req=out/'requests.in'
    req.write_bytes(stream())
    meta=dict(base='4013017872afbb6b308659f49290cb9861af7c0e',model=MODEL,weights=SHA,
              revision='a06e946bb6b655725eafa393f4a9745d460374c9',binary=sha(EXE),inputs=sha(req),
              lock=sha(HERE/'lock.sha256'),threads=4,accelerator=None,cap=CAP)
    (out/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')
    with (out/'runtime.log').open('xb') as log:
        subprocess.run([EXE,models/MODEL,req,out/'trace.tsv'],check=True,stderr=log,
                       env=dict(os.environ,OMP_NUM_THREADS='4'))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
