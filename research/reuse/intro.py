"""Post-run ablation. Limit the identical-input cache to its first 32 tokens."""
from pathlib import Path
import json
import os
import subprocess
import sys
from study import HERE,MODEL,WEIGHTS,sha,jobs


def fixture():
    return b''.join(f'{k} {m} {reset} {len(t.encode())}\n'.encode()+t.encode()
                    for k,m,reset,t,r in jobs() if m=='reuse' or r is None)


def run(models,folder):
    assert sha(models/MODEL)==WEIGHTS
    assert not (folder/'intro.tsv').exists()
    src=(HERE/'session.cpp').read_text()
    code=src.replace('std::min(common,n-1)/block*block','std::min(32,std::min(common,n-1))/block*block')
    assert code!=src
    tree=Path('build-stage2')
    path=tree/'intro90.cpp'
    path.write_text(code.replace('../../bench/model.hpp','../bench/model.hpp'))
    build=(HERE/'build.sh').read_text().replace('research/reuse/session.cpp',str(path)).replace('out/session','out/intro90')
    subprocess.run(['bash','-c',build],check=True)
    exe=tree/'out/intro90'
    req=folder/'intro.in'
    req.write_bytes(fixture())
    (folder/'intro.json').write_text(json.dumps(dict(binary=sha(exe),inputs=sha(req),source=sha(path),
        script=sha(Path(__file__)),weights=WEIGHTS),indent=2)+'\n')
    with (folder/'intro.log').open('xb') as log:
        subprocess.run([exe,models/MODEL,req,folder/'intro.tsv'],check=True,stderr=log,
                       env=dict(os.environ,OMP_NUM_THREADS='4'))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
