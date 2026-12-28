"""Run each model separately, with a common order for shared tasks."""
import csv
import hashlib
import json
import platform
import random
import subprocess
import sys
from pathlib import Path
from time import perf_counter

ROOT=Path(__file__).parent
EXE=Path('build-stage2/out/recurrent')
MODELS={
 'r':('latestissue/rwkv7-g1-0.4b-gguf','bedfa67c5d177b516aa173a1d1388a3f1b26bf3b','rwkv7-g1-0.4b-Q8_0.gguf','232a6bca8001212b88ca7e1d5c221a0d4e8693987009b77e52b560cf0abd61dc'),
 'q':('Qwen/Qwen3-0.6B-GGUF','23749fefcc72300e3a2ad315e1317431b06b590a','Qwen3-0.6B-Q8_0.gguf','9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031'),
 'b':('unsloth/Qwen3-4B-Instruct-2507-GGUF','a06e946bb6b655725eafa393f4a9745d460374c9','Qwen3-4B-Instruct-2507-Q4_K_M.gguf','3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597')}
ARCHIVE=(ROOT/'archive.txt').read_text()
with (ROOT/'cases.tsv').open() as f:
    CASES=list(csv.DictReader(f,delimiter='\t'))


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def question(i,long):
    c=CASES[i//2]
    note=c['change' if i%2 else 'keep']
    return c['record']+'\n'+note+'\n'+(ARCHIVE if long else '')+c['ask']


def chat(m,s):
    if m=='r':
        return 'User: '+s+'\n\nAssistant:'
    return '<|im_start|>user\n'+s+'<|im_end|>\n<|im_start|>assistant\n'+('<think>\n\n</think>\n\n' if m=='q' else '')


def jobs(m):
    order=[(i,j) for i in range(2*len(CASES)) for j in range(2)]
    random.Random(9601).shuffle(order)
    yield 'warm',chat(m,'Write a sentence about a bicycle.')
    for i,j in order:
        if m!='b' or j==0:
            yield f'{i}-{j}',chat(m,question(i,j))


def run(d,paths):
    d.mkdir(exist_ok=True,parents=True)
    meta=dict(base='535a3eee39c103d88c8fca84f5ed1d365333e370',system=platform.platform(),
              python=platform.python_version(),binary=sha(EXE),manifest=sha(ROOT/'lock.sha256'),
              models=MODELS,runs={})
    for m,path in zip(MODELS,paths,strict=True):
        if sha(path)!=MODELS[m][-1]:
            raise ValueError(m)
        blob=bytearray()
        for tag,prompt in jobs(m):
            b=prompt.encode()
            blob.extend(f'{tag} {len(b)}\n'.encode()+b)
        out=d/(m+'.tsv')
        with out.open('xb') as f,(d/(m+'.log')).open('wb') as log:
            start=perf_counter()
            subprocess.run([EXE,path,m],input=blob,stdout=f,stderr=log,check=True)
            elapsed=perf_counter()-start
        meta['runs'][m]=dict(seconds=elapsed,output=sha(out),input=hashlib.sha256(blob).hexdigest())
        (d/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')
        print(m,elapsed,flush=True)


if __name__=='__main__':
    run(Path(sys.argv[1]),list(map(Path,sys.argv[2:])))
