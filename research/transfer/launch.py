from pathlib import Path
import sys
import random
import json
import subprocess
from data93 import HERE,pairs,sha,BIG,SMALL
from fit import fit

BASE='2040f76c529e28d1ef4ca69e8e46c1cf1e140f15'
EXE=Path('build-stage2/out/transfer-run')
COLLECT=Path('build-stage2/out/transfer-collect')


def jobs():
    rows=pairs('test')
    assert len(rows)==24 and len({s for s,*_ in rows+pairs('train')})==72
    for m in 'BLWS':
        yield -1,m,'The flag is blue. Is the flag blue?'
    gen=random.Random(9342)
    for arms in ('SBWL','YN'):
        order=[(i,m) for m in arms for i in range(len(rows))]
        gen.shuffle(order)
        for i,m in order:
            yield i,m,rows[i][0]


def stream():
    return ''.join(f'{i} {m}\t{s}\n' for i,m,s in jobs())


def run(big,small,d):
    assert sha(big)==BIG and sha(small)==SMALL
    assert not (d/'trace.tsv').exists()
    fit(d)
    (d/'jobs.in').write_text(stream())
    meta=dict(base=BASE,reader='Qwen3-4B-Instruct-2507-Q4_K_M.gguf',
              revision='a06e946bb6b655725eafa393f4a9745d460374c9',reader_sha=BIG,
              writer='Qwen3-0.6B-Q8_0.gguf',writer_revision='23749fefcc72300e3a2ad315e1317431b06b590a',
              writer_sha=SMALL,run=sha(EXE),collector=sha(COLLECT),jobs=sha(d/'jobs.in'),
              lock=sha(HERE/'lock.sha256'),threads=4,cap=64,accelerator=None)
    (d/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')
    with (d/'run.log').open('xb') as log:
        subprocess.run([EXE,big,small,d/'readout.bin',d/'jobs.in',d/'trace.tsv',d/'test.bin'],stderr=log,check=True)


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
