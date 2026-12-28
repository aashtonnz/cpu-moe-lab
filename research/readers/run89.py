"""Run two readers behind an identical selector, without exposing references."""
import json
import os
from pathlib import Path
import platform
import random
import subprocess
import sys
from requests89 import make,digest
from compare import BIN,MODELS,hashfile,render,timed
from selectors88 import candidates,route
from clock_score import direct

HERE=Path(__file__).resolve().parent
READERS={'lfm':MODELS['lfm25'],'qwen':dict(
    repo='unsloth/Qwen3-4B-Instruct-2507-GGUF',revision='a06e946bb6b655725eafa393f4a9745d460374c9',
    filename='Qwen3-4B-Instruct-2507-Q4_K_M.gguf',bytes=2497281120,template='large',
    sha256='3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597')}
CAP={'short':24,'room':80}
COMMON='Use only the information given. If the answer is missing, say UNKNOWN. Use the shortest exact words or a number without units.'
STYLE={'short':'Give only the answer.',
       'room':'You may give one short supporting fact or calculation. Put the answer alone on the last line.'}


def decide(text):
    key,value=route(text)
    op=None
    if value is not None:
        args=candidates(text)[key]
        if key=='C':
            parsed=direct(*args)
            op=[parsed['events'],parsed['query']]
        else:
            op=args
    return dict(key=key,value=value,op=op)


def jobs(texts,decisions):
    ids=[i for i,d in enumerate(decisions) if d['value'] is None]
    # Shadow the last four operation pairs for diagnosis. No change to the main policy.
    ids.extend(i for i in range(len(texts)-8,len(texts)) if i not in ids)
    random.Random(890).shuffle(ids)
    return [-1]+ids


def inputs(model,style,texts,decisions):
    stream=bytearray()
    for i in jobs(texts,decisions):
        msg='Reply READY.' if i<0 else COMMON+' '+STYLE[style]+'\n\n'+texts[i]
        raw=render([msg],READERS[model]['template']).encode()
        stream.extend(f"{digest(f'{model}/{style}/{i}')[:16]} {len(raw)}\n".encode()+raw)
    return bytes(stream)


def run(src,models,out):
    rows=make(src)
    texts=[x['text'] for x in rows]
    out.mkdir(parents=True,exist_ok=False)
    decisions=[]
    for t in texts:
        d,ms=timed(decide,t)
        decisions.append(dict(d,ms=ms))
    order=[('lfm','short'),('qwen','short'),('qwen','room'),('lfm','room')]
    meta=dict(readers=READERS,caps=CAP,order=order,helpers=decisions,
              data=digest(json.dumps(rows,sort_keys=True)),lock=hashfile(HERE/'lock.sha256'),
              inputs={},binary=hashfile(BIN),threads=4,python=platform.python_version(),
              platform=platform.platform(),base='ceb31a029e068317c4654ec5ef780ae2723a4c3c')
    for key,info in READERS.items():
        assert hashfile(models/info['filename'])==info['sha256']
    for model,style in order:
        name=model+'-'+style
        p=out/(name+'.in')
        p.write_bytes(inputs(model,style,texts,decisions))
        meta['inputs'][name]=hashfile(p)
    (out/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')
    print(meta['data'],len(jobs(texts,decisions)),flush=True)
    for model,style in order:
        name=model+'-'+style
        with (out/(name+'.log')).open('xb') as log:
            subprocess.run([BIN,models/READERS[model]['filename'],out/(name+'.in'),out/(name+'.tsv'),
                            str(CAP[style])],stderr=log,env=dict(os.environ,OMP_NUM_THREADS='4'),check=True)
        print(name,'complete',flush=True)


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
