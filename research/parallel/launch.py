"""Build the job list, log input hashes and run the frozen application."""
from pathlib import Path
import json
import random
import subprocess
import sys
from fit import sha

BASE='c5fe87606898a6b782f83a9afcfa9bcdd95a00d0'
MODEL='9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031'
REV='23749fefcc72300e3a2ad315e1317431b06b590a'
ROOT=Path(__file__).parent
EXE=Path('build-stage2/out/parallel-run')
COLLECT=Path('build-stage2/out/parallel-collect')


def cases():
    return [s.split('\t') for s in (ROOT/'test.tsv').read_text().splitlines()]


def jobs():
    tests=cases()
    assert len(tests)==15
    assert not set(x[1] for x in tests).intersection((ROOT/'training.txt').read_text().splitlines())
    seq=[(i,m) for i in range(len(tests)) for m in 'SLAB']
    random.Random(9203).shuffle(seq)
    for i,m in [(i,'R') for i in range(len(tests))]+seq:
        yield i,m,tests[i][1]


def run(model,folder):
    assert sha(model)==MODEL
    assert not (folder/'trace.tsv').exists()
    assert json.loads((folder/'fit.json').read_text())['heads']==sha(folder/'heads.bin')
    req=folder/'jobs.in'
    req.write_text(''.join(f'{i} {m}\t{s}\n' for i,m,s in jobs()))
    meta=dict(base=BASE,model='Qwen3-0.6B-Q8_0.gguf',revision=REV,weights=MODEL,
              binary=sha(EXE),collect=sha(COLLECT),inputs=sha(req),lock=sha(ROOT/'lock.sha256'),
              threads=4,cap=128,accelerator=None)
    (folder/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')
    with (folder/'run.log').open('xb') as log:
        subprocess.run([EXE,model,folder/'heads.bin',req,folder/'trace.tsv'],check=True,stderr=log)


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
