"""Fit a writer, time direct construction, and run established models on the same records."""
import hashlib
import json
import platform
import random
import subprocess
import sys
from time import perf_counter_ns as now
from data99 import Path,ROOT,read,sha,cases
from learn99 import train,write,listing

sys.path.insert(0,str(ROOT.parent/'writers'))
from launch98 import call,MODELS,EXE

BASE='031811ca3cad4d599933427fc0e316f95b9ec7ea'
ARMS=('learned','general','list','l','q')
REPEATS=100


def prompt(fs):
    return ('Write a concise description in natural English sentences using all the facts below. '
            'Each row gives a subject, a property and its value in that order. Preserve who did what. '
            'State any unknown value as unknown. Do not add details. Return only the description.\n'+listing(fs))


def recipe(m,fs,method):
    if method=='list':
        return listing(fs),[]
    return write(m if method=='learned' else dict(m,table={}),fs)


def digest(m):
    return hashlib.sha256(json.dumps(m,sort_keys=True).encode()).hexdigest()


def cpu(d,inputs,model):
    rng=random.Random(9911)
    order=[(i,k) for i in range(len(inputs)) for k in ARMS[:3]]
    fixed={}
    times={key:[] for key in order}
    # Input boundary for every method is a native list of triples.
    for _ in range(REPEATS+1):
        rng.shuffle(order)
        for i,k in order:
            facts=inputs[i]['facts']
            start=now()
            text,details=recipe(model,facts,k)
            raw=text.encode()
            elapsed=now()-start
            if (i,k) not in fixed:
                fixed[i,k]=raw,details
            else:
                assert fixed[i,k]==(raw,details)
                times[i,k].append(elapsed)
    rows=[dict(i=i,method=k,text=raw.decode(),details=det,ns=times[i,k])
          for (i,k),(raw,det) in sorted(fixed.items())]
    (d/'cpu.json').write_text(json.dumps(rows,ensure_ascii=False)+'\n')


def main(folder,weights,d):
    d.mkdir(exist_ok=True,parents=True)
    training=read(folder,'train')
    begin=now()
    model=train(training)
    cost=now()-begin
    inputs=cases(folder)
    paths=[weights/r[2] for r in MODELS.values()]
    for key,path in zip(MODELS,paths):
        assert sha(path)==MODELS[key][3]
    meta=dict(base=BASE,system=platform.platform(),python=platform.python_version(),lock=sha(ROOT/'lock.sha256'),
              fit_ns=cost,learned=digest(model),exe=sha(EXE),checkpoints=MODELS,case_hash=digest(inputs))
    cpu(d,inputs,model)
    order=[(i,m) for i in range(len(inputs)) for m in ARMS[3:]]
    random.Random(9912).shuffle(order)
    with (d/'trace.jsonl').open('x') as f,(d/'neural.log').open('wb') as log:
        start=now()
        with subprocess.Popen([EXE,*paths],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log) as child:
            assert child.stdout.readline()==b'ready\n'
            meta['load_ns']=now()-start
            for m in ARMS[3:]:
                call(child,m,'Write one sentence about a tree.',32,now())
            for j,(i,m) in enumerate(order):
                fs=inputs[i]['facts']
                start=now()
                answer=call(child,m,prompt(fs),128,start)
                print(json.dumps(dict(i=i,method=m,answer=answer),separators=(',',':')),file=f,flush=True)
                if j%8==7:
                    print(j+1,'of',len(order),flush=True)
            child.stdin.close()
            assert child.wait()==0
    meta['files']={name:sha(d/name) for name in ['cpu.json','trace.jsonl']}
    (d/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
