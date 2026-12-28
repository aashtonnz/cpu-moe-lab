"""Exploratory transfer of the two-order agreement check to T-100."""
import random
import subprocess
from time import perf_counter_ns as now
from run101 import Path,ROOT,EXE,MODELS,Reader,request,parse,sys,sha,json
from read100 import cases as earlier


def dispatch(reader,child,q,note):
    start=now()
    name,roles=parse(q)
    primary=reader.run('joint',q,note)
    reverse=reader.run('joint',request(name,roles[::-1]),note)
    a=[p['value'] for p in primary['picks']]
    b=[p['value'] for p in reverse['picks']][::-1]
    agree=a==b
    check_ns=now()-start
    answer=primary if agree else reader.run('q',q,note,child)
    return dict(a=a,b=b,agree=agree,check_ns=check_ns,answer=answer,ns=now()-start)


def main(path,web,weights,d):
    assert sha(d/'adapter.safetensors')==json.loads((d/'fit.json').read_text())['sha']
    assert sha(EXE)==json.loads((d/'meta.json').read_text())['exe']
    paths=[weights/f for _,_,f,_ in MODELS.values()]
    for p,(_,_,_,h) in zip(paths,MODELS.values()):
        assert sha(p)==h
    reader=Reader(path,d,web)
    tasks=earlier()
    order=list(range(len(tasks)))
    random.Random(10105).shuffle(order)
    with (d/'route.jsonl').open('x') as f,(d/'route.log').open('wb') as log:
        with subprocess.Popen([EXE,*paths],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log) as child:
            assert child.stdout.readline()==b'ready\n'
            for m in ('joint','q'):
                reader.run(m,'Give the current author and editor of Ice Wall.',
                           'Amy West wrote Ice Wall. Ken Green edited it.',child)
            for i in order:
                t=tasks[i]
                row=dispatch(reader,child,t['request'],t['source'])
                print(json.dumps(dict(i=i,**row),ensure_ascii=False),file=f,flush=True)
            child.stdin.close()
            assert child.wait()==0


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
