from pathlib import Path
from time import perf_counter_ns
import hashlib
import json
import platform
import subprocess
import sys
from jobs94 import HERE,MODELS,sha,jobs,prepare

BASE='3ad231385838989ab18c485d6297357027917cc6'
EXE=Path('build-stage2/out/workpad')


def launch(models,d):
    for name,rev,checksum in MODELS.values(): assert sha(models/name)==checksum
    d.mkdir(parents=True,exist_ok=False)
    meta=dict(base=BASE,models=MODELS,lock=sha(HERE/'lock.sha256'),binary=sha(EXE),
              threads=4,cap=96,accelerator=None,python=platform.python_version())
    (d/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')
    with (d/'engine.log').open('xb') as log,(d/'trace.jsonl').open('x') as out,subprocess.Popen(
            [EXE,models/MODELS['s'][0],models/MODELS['b'][0]],stderr=log,
            stdin=subprocess.PIPE,stdout=subprocess.PIPE) as child:
        for key,i,m,q,extra in jobs():
            start=perf_counter_ns()
            note,raw=prepare(m,q,extra)
            header=f"{key} {'b' if m=='B' else 's'} {len(raw)}\n".encode()
            prepared=perf_counter_ns()
            child.stdin.write(header+raw)
            child.stdin.flush()
            response=child.stdout.readline()
            end=perf_counter_ns()
            assert response.startswith(key.encode()+b'\t'),response
            record=dict(tag=key,note=note,prompt=hashlib.sha256(raw).hexdigest(),
                        setup_ns=prepared-start,total_ns=end-start,line=response.decode().rstrip('\n'))
            print(json.dumps(record,ensure_ascii=False),file=out,flush=True)
        child.stdin.close()
        assert child.wait()==0


if __name__=='__main__':
    launch(*map(Path,sys.argv[1:]))
