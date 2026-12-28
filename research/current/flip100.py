"""Exploratory test of option-order sensitivity. No changes to the note or writer."""
import subprocess
import random
from read100 import (Path,MODELS,sha,sys,now,cases,json,parse,spans,choice,pointer,decide)
from run100 import EXE


def main(weights,d):
    tasks=cases()
    paths=[weights/f for _,_,f,_ in MODELS.values()]
    metadata=json.loads((d/'meta.json').read_text())
    assert sha(EXE)==metadata['exe']
    for path,(_,_,_,h) in zip(paths,MODELS.values()):
        assert sha(path)==h
    order=[(i,a) for i in range(len(tasks)) for a in 'LQ']
    random.Random(10002).shuffle(order)
    with (d/'flip.jsonl').open('x') as f, (d/'flip.log').open('wb') as log:
        with subprocess.Popen([EXE,*paths],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log) as child:
            assert child.stdout.readline()==b'ready\n'
            for i,a in order:
                t=tasks[i]
                opts=spans(parse(t['request'])[0],t['source'])
                opts[1:]=reversed(opts[1:])
                info=pointer(child,a,choice(t['request'],t['source'],opts),len(opts))
                print(json.dumps(dict(i=i,arm=a,**info)),file=f,flush=True)
            child.stdin.close()
            assert child.wait()==0


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
