"""Each request starts with fresh context. There is no memory across edits."""
import sys,json,subprocess,random,platform
from time import perf_counter_ns as now
from safetensors.torch import load_file
from reader import Features,Head,torch,ROOT,Path,sha,reply
from cases import cases
from engine102 import Session,MODELS,BACKEND
import transformers,tokenizers

ARMS=['span','learned','qwen']
BASE='ce88c59b95b9396516648931b387f06dc24252c4'


def jobs():
    out=[(i,j,m) for i in range(10) for j in range(5) for m in ARMS]
    random.Random(10302).shuffle(out)
    return out


def live(m,q,doc,reader,head,child):
    start=now()
    if m=='qwen':
        r=Session(None,child).reply(m,doc,q)
        r['backend_ns']=r.pop('ns')
    elif m=='span':
        r=reader.read(q,[doc])[0]
    else:
        r=reply(reader,head,q,doc)
    r['answer'].encode()
    return dict(r,ns=now()-start)


def run(base,weights,d):
    path=weights/MODELS['q'][2]
    assert sha(path)==MODELS['q'][3]
    items=cases()
    assert not set(r[2] for r in json.loads((d/'ids.json').read_text())) & set(s['section'] for s in items)
    meta=dict(base=BASE,qwen=MODELS['q'],backend=sha(BACKEND),lock=sha(ROOT/'lock.sha256'),
              python=platform.python_version(),platform=platform.platform(),gpu=None,threads=4,
              torch=torch.__version__,transformers=transformers.__version__,tokenizers=tokenizers.__version__)
    p=d/'head.safetensors'
    assert sha(p)==json.loads((d/'fit.json').read_text())['head']
    start=now()
    reader=Features(base)
    head=Head().eval()
    head.load_state_dict(load_file(str(p)))
    meta['reader_load_ns']=now()-start
    with (d/'trace.jsonl').open('x') as f,(d/'backend.log').open('wb') as log:
        start=now()
        with subprocess.Popen([BACKEND,path,'/dev/stdin','/dev/stdout'],stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE,stderr=log) as child:
            for m in ARMS:
                live(m,'How many animals in total?','In the barn there are 6 cats and 5 dogs.',reader,head,child)
            meta['startup_warm_ns']=now()-start
            for k,(i,j,m) in enumerate(jobs()):
                t=items[i]['turns'][j]
                r=live(m,t['q'],t['doc'],reader,head,child)
                print(json.dumps(dict(i=i,j=j,m=m,**r),ensure_ascii=False),file=f,flush=True)
                if k%10==9:
                    print(k+1,'of 150',flush=True)
            child.stdin.close()
            assert child.wait()==0
    meta['trace']=sha(d/'trace.jsonl')
    (d/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
