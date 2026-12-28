"""Compare whole-document QA, direct generation and a live selective system."""
import json
import random
import platform
import subprocess
import sys
from pathlib import Path
from engine102 import ROOT,MODELS,sha,BACKEND,now,Session,Extractor,torch
from data102 import sessions
import transformers
import tokenizers

ARMS=['fast','qwen','select']
BASE='66450fa30753e9fbd94afc7401b4c39d14eec248'


def jobs():
    order=[(i,m) for i in range(8) for m in ARMS]
    random.Random(10201).shuffle(order)
    return order


def main(base,weights,d):
    d.mkdir(parents=True,exist_ok=True)
    path=weights/MODELS['q'][2]
    assert sha(path)==MODELS['q'][3]
    ts=sessions()
    meta=dict(base=BASE,exe=sha(BACKEND),qwen=MODELS['q'],lock=sha(ROOT/'lock.sha256'),
              python=platform.python_version(),platform=platform.platform(),threads=4,gpu=None,
              torch=torch.__version__,transformers=transformers.__version__,tokenizers=tokenizers.__version__)
    start=now()
    extractor=Extractor(base)
    meta['reader_ns']=now()-start
    with (d/'trace.jsonl').open('x') as f,(d/'backend.log').open('wb') as log:
        start=now()
        with subprocess.Popen([BACKEND,path,'/dev/stdin','/dev/stdout'],stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE,stderr=log) as child:
            for m in ARMS:
                Session(extractor,child).reply(m,'Flights cost 25 dollars. Hotels cost 50 dollars.','What is the total cost?')
            meta['load_and_warm_ns']=now()-start
            for k,(i,m) in enumerate(jobs()):
                session=Session(extractor,child)
                for j,t in enumerate(ts[i]['turns']):
                    res=session.reply(m,t['doc'],t['question'])
                    print(json.dumps(dict(i=i,j=j,m=m,**res),ensure_ascii=False),file=f,flush=True)
                print(k+1,'of 24 sessions complete',flush=True)
            child.stdin.close()
            assert child.wait()==0
    meta['trace']=sha(d/'trace.jsonl')
    (d/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
