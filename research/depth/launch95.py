"""Generate ordinary and traced responses, then score stored states independently."""
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).parent
EXE=Path('build-stage2/out/depth')
BASE='a8751d3233dffa2f1fc4b1afe232e94d69cf20d8'
SHA='3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597'
REV='a06e946bb6b655725eafa393f4a9745d460374c9'


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def cases():
    return [s.split('\t') for s in (ROOT/'questions.tsv').read_text().splitlines()]


def jobs():
    rows=cases()
    order=list(range(len(rows)))
    random.Random(9509).shuffle(order)
    return [(-1,'Write a short sentence about a cat.')]+[(i,rows[i][2]) for i in order]


def stream():
    return ''.join(f'{i}\t{s}\n' for i,s in jobs())


def run(model,d):
    assert sha(model)==SHA
    d.mkdir(parents=True,exist_ok=False)
    req=d/'input.tsv'
    req.write_text(stream())
    meta=dict(base=BASE,weights=SHA,revision=REV,model='Qwen3-4B-Instruct-2507-Q4_K_M.gguf',
              binary=sha(EXE),lock=sha(ROOT/'lock.sha256'),inputs=sha(req),cap=49,threads=4,
              accelerator=None,platform=platform.platform())
    def save():
        (d/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')
    def execute(name,*args):
        print(name,flush=True)
        with (d/(name+'.log')).open('xb') as log:
            subprocess.run([EXE,*args],check=True,stderr=log,env=dict(os.environ,OMP_NUM_THREADS='4'))
    save()
    execute('base','run',model,req,d/'base.tsv')
    execute('trace','trace',model,req,d/'trace.tsv',d/'states.bin')
    meta['states']=sha(d/'states.bin')
    save()
    with TemporaryDirectory(dir=d) as tmp:
        cut=Path(tmp)/'first24.gguf'
        execute('extract','cut',model,cut)
        meta['cut']=sha(cut)
        meta['cut_size']=cut.stat().st_size
        save()
        execute('shallow','run',cut,req,d/'shallow.tsv')
    execute('probe','probe',model,d/'states.bin',d/'probe.tsv')
    for name in ['base','trace','shallow','probe']:
        meta[name+'_sha']=sha(d/(name+'.tsv'))
    save()


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
