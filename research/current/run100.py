import random
import subprocess
import platform
import tokenizers
from read100 import (Path,MODELS,sha,read,train,Judge,ROOT,sys,np,ort,json,now,answer,cases)

BASE='ac62d74a5791a1cbd9e97b3e91ff7fa15c3be791'
EXE=Path('build-stage2/out/current')
ARMS=['judge','L','Q','l','q','given']


def jobs(n):
    order=[(i,a) for i in range(n) for a in ARMS]
    random.Random(10001).shuffle(order)
    return order


def main(web,nli,weights,d):
    d.mkdir(exist_ok=True,parents=True)
    paths=[weights/f for _,_,f,_ in MODELS.values()]
    for path,(_,_,_,h) in zip(paths,MODELS.values()):
        assert sha(path)==h
    meta=dict(base=BASE,lock=sha(ROOT/'lock.sha256'),exe=sha(EXE),system=platform.platform(),
              models=MODELS,python=platform.python_version(),numpy=np.__version__,
              onnxruntime=ort.__version__,tokenizers=tokenizers.__version__,threads=4,gpu=None)
    start=now()
    model=train(read(web,'train'))
    meta['writer_ns']=now()-start
    start=now()
    judge=Judge(nli)
    meta['judge_ns']=now()-start
    tasks=cases()
    with (d/'raw.jsonl').open('x') as f,(d/'backend.log').open('wb') as log:
        begin=now()
        with subprocess.Popen([EXE,*paths],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log) as child:
            assert child.stdout.readline()==b'ready\n'
            meta['backend_ns']=now()-begin
            for arm in ARMS:
                answer(model,judge,child,arm,'Give the current owner and location of Snow Park.',
                       'Snow Park is in Denton. Bright Group owns it.',['Bright Group','Denton'] if arm=='given' else None)
            for j,(i,a) in enumerate(jobs(len(tasks))):
                t=tasks[i]
                res=answer(model,judge,child,a,t['request'],t['source'],t['key'] if a=='given' else None)
                print(json.dumps(dict(i=i,arm=a,**res),ensure_ascii=False),file=f,flush=True)
                if j%12==11:
                    print(j+1,'jobs completed',flush=True)
            child.stdin.close()
            assert child.wait()==0
    meta['trace']=sha(d/'raw.jsonl')
    (d/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
