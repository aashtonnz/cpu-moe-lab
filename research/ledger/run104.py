"""Warm resident models. Fresh session per document and method. Full current text every turn."""
from cases104 import ROOT,Path,sys,cases,json
from index104 import Memory,query,clock
from reader import Features,Head,reply,torch,sha
from engine102 import Session,MODELS,BACKEND
from safetensors.torch import load_file
import transformers,tokenizers
import platform,random,subprocess

BASE='c5550a5fa0b800f43f3219036832c7f7d5e896fc'
ARMS=['index','rebuild','forced','previous','qwen']


def jobs(items):
    jobs=[(i,m) for i,item in enumerate(items) for m in ARMS
          if m!='qwen' or item['turns'][0].get('direct',True)]
    random.Random(10401).shuffle(jobs)
    return jobs


def live(m,doc,q,reader,head,session,memory):
    start=clock()
    if m=='qwen':
        r=session.reply('qwen',doc,q)
        r['pipe_ns']=r.pop('ns')
    elif m=='previous':
        r=reply(reader,head,q,doc)
    else:
        if m=='rebuild':
            memory=Memory()
        r=query(memory,doc,q,lambda prompt,text:reader.read(prompt,[text])[0]['answer'],m=='forced')
        r['query_ns']=r.pop('ns')
    r['answer'].encode()
    return dict(r,ns=clock()-start)


def run(base,weights,adapter,d):
    d.mkdir(parents=True,exist_ok=True)
    path=weights/MODELS['q'][2]
    assert sha(path)==MODELS['q'][3]
    assert sha(adapter)==json.loads((ROOT.parent/'quantities/recorded/fit.json').read_text())['head']
    items=cases()
    meta=dict(base=BASE,qwen=MODELS['q'],backend=sha(BACKEND),adapter=sha(adapter),lock=sha(ROOT/'lock.sha256'),
              python=platform.python_version(),platform=platform.platform(),gpu=None,threads=4,
              torch=torch.__version__,transformers=transformers.__version__,tokenizers=tokenizers.__version__)
    start=clock()
    reader=Features(base)
    head=Head().eval()
    head.load_state_dict(load_file(str(adapter)))
    meta['reader_load_ns']=clock()-start
    with (d/'trace.jsonl').open('x') as f,(d/'backend.log').open('wb') as log:
        start=clock()
        with subprocess.Popen([BACKEND,path,'/dev/stdin','/dev/stdout'],stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE,stderr=log) as child:
            doc='Nora has 4 cats. Jan has 9 cats.'
            for m in ARMS:
                live(m,doc,'How many cats do Nora and Jan have in total?',reader,head,Session(None,child),Memory())
            live('index',doc,'Who owns 4 cats?',reader,head,None,Memory())
            meta['warm_ns']=clock()-start
            order=jobs(items)
            for k,(i,m) in enumerate(order):
                session=Session(None,child)
                memory=Memory()
                for j,t in enumerate(items[i]['turns']):
                    r=live(m,t['doc'],t['q'],reader,head,session,memory)
                    print(json.dumps(dict(i=i,j=j,m=m,**r),ensure_ascii=False),file=f,flush=True)
                if k%10==0:
                    print(k+1,'of',len(order),flush=True)
            child.stdin.close()
            assert child.wait()==0
    meta['trace']=sha(d/'trace.jsonl')
    (d/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
