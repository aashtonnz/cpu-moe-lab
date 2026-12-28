"""Count identical leading Qwen tokens. This does not measure speed or reuse state."""
from pathlib import Path
import json
import os
import subprocess
import sys
from run89 import READERS,hashfile,make,render,COMMON,STYLE,digest


def common(left,right):
    return next((i for i,(a,b) in enumerate(zip(left,right)) if a!=b),min(len(left),len(right)))


def overlap(src,folder,weights,release):
    info=READERS['qwen']
    model=weights/info['filename']
    assert hashfile(model)==info['sha256']
    meta=json.loads((folder/'meta.json').read_text())
    rows=make(src)
    ids=[i for i,r in enumerate(meta['helpers']) if r['value'] is None]
    assert ids==list(range(48))
    key='qwen-short'
    lengths={line.split('\t')[0]:int(line.split('\t')[1]) for line in (folder/(key+'.tsv')).read_text().splitlines()}
    msgs=[render([COMMON+' '+STYLE['short']+'\n\n'+rows[i]['text']],info['template']) for i in ids]
    # Special marker boundaries isolate each chat, with no extra spaces.
    sep='<|endoftext|>'
    assert all(sep not in m for m in msgs)
    tokens=json.loads(subprocess.check_output([release/'llama-tokenize','-m',model,'--stdin','--ids',
        '--no-bos','--no-escape','--log-disable'],input=sep.join(msgs).encode(),
        env=dict(os.environ,LD_LIBRARY_PATH=str(release))))
    parts=[[]]
    for t in tokens:
        if t==151643:
            parts.append([])
        else:
            parts[-1].append(t)
    assert len(parts)==len(ids)
    assert all(len(p)==lengths[digest('qwen/short/'+str(i))[:16]] for i,p in enumerate(parts))
    base=min(common(parts[0],p) for p in parts)
    both=[common(a,b) for a,b in zip(parts[::2],parts[1::2])]
    saved=sum(max((common(p,other) for other in parts[:i]),default=0) for i,p in enumerate(parts))
    return dict(requests=len(parts),tokens=sum(map(len,parts)),common=base,
                one_shared_prefix=base*(len(parts)-1),within_pairs=sum(both),
                common_then_pairs=base*(len(parts)//2-1)+sum(both),
                perfect_retention=saved,interaction_lengths=list(map(len,parts)),paired_prefixes=both)


if __name__=='__main__':
    print(json.dumps(overlap(*map(Path,sys.argv[1:])),indent=2))
