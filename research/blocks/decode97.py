"""Single-sequence CPU inference. Tokens are shown only after all earlier blanks close."""
from contextlib import contextmanager
import hashlib
from pathlib import Path
import subprocess
from time import perf_counter

from tokenizers import Tokenizer

ROOT=Path(__file__).parent
EXE=Path('build-stage2/out/blocks')
MASK=151665
STOP=151645
LIMIT=64
POLICY={'serial':None,'careful':(8,.90),'wide':(32,.20),'all':(32,0.)}


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def prompt(question):
    return ('<|im_start|>system\nYou are a helpful assistant.<|im_end|>\n'
            '<|im_start|>user\n'+question+'<|im_end|>\n<|im_start|>assistant\n')


@contextmanager
def backend(d,model,log):
    tok=Tokenizer.from_file(str(d/(model+'.json')))
    with log.open('wb') as f,subprocess.Popen([EXE,d/(model+'.gguf'),model],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=f,text=True) as p:
        if p.stdout.readline().strip()!='ready':
            raise RuntimeError(log)
        def step(pos,ids,ask):
            flags=''.join(str(ask.get(i,0)) for i in range(len(ids)))
            print(pos,len(ids),flags,*ids,file=p.stdin,flush=True)
            fields=p.stdout.readline().split()
            if len(fields)!=len(ask)+2:
                raise RuntimeError((fields,ask,log))
            scores={}
            for field in fields[:-2]:
                i,t,prob,z=field.split(':')
                scores[int(i)]=(int(t),float(prob),float(z))
            assert scores.keys()==ask.keys()
            return scores,float(fields[-2]),int(fields[-1])
        try:
            yield tok,step
        finally:
            p.stdin.close()
            if p.wait():
                raise RuntimeError(log)


def run(tok,step,question,policy):
    start=perf_counter()
    def elapsed():
        return (perf_counter()-start)*1000
    ids=tok.encode(prompt(question),add_special_tokens=False).ids
    n=len(ids)
    assert 32<n<=256 and MASK not in ids
    cap=n+LIMIT
    pos=0
    events=[]
    shown=[]
    def publish(kind,at,count,items,forward,rss):
        nonlocal shown
        stable=[]
        stop=False
        for t in ids[n:cap]:
            if t==MASK:
                break
            if t==STOP:
                stop=True
                break
            stable.append(t)
        assert stable[:len(shown)]==shown
        shown=stable
        text=tok.decode(shown,skip_special_tokens=True)
        events.append(dict(kind=kind,pos=at,count=count,put=items,forward=forward,
                           rss=rss,stable=len(shown),ms=elapsed()))
        if stop or len(shown)==LIMIT:
            return dict(prompt=n,events=events,ids=shown,text=text.strip(),stop='end' if stop else 'cap',
                        total=elapsed())
    if policy=='serial':
        while True:
            chunk=ids[pos:]
            scores,fw,rss=step(pos,chunk,{len(chunk)-1:1})
            t=scores[len(chunk)-1][0]
            ids.append(t)
            answer=publish('read' if pos==0 else 'next',pos,len(chunk),[[pos+len(chunk),t]],fw,rss)
            if answer:
                return answer
            pos+=len(chunk)
    window,threshold=POLICY[policy]
    # A complete block is read once for its permanent cache and the next seed.
    while True:
        if len(ids)>=pos+32 and MASK not in ids[pos:pos+32]:
            scores,fw,rss=step(pos,ids[pos:pos+32],{31:1})
            items=[]
            if len(ids)==pos+32:
                t=scores[31][0]
                assert t!=MASK
                ids.append(t)
                items.append([pos+32,t])
            answer=publish('read' if pos+32<=n else 'cache',pos,32,items,fw,rss)
            pos+=32
        else:
            ids.extend([MASK]*(pos+32-len(ids)))
            blank=ids.index(MASK,pos)
            assert pos<blank<pos+32 and blank<cap
            end=pos+((blank-pos)//window+1)*window
            places=[i for i in range(blank,end) if ids[i]==MASK]
            # Given position i-1, score i. No other output rows are needed.
            scores,fw,rss=step(pos,ids[pos:pos+32],{i-1-pos:2 for i in places})
            best=max(places,key=lambda i:scores[i-1-pos][1])
            items=[]
            for i in places:
                t,p,_=scores[i-1-pos]
                if p>threshold or i==best:
                    assert t!=MASK
                    ids[i]=t
                    items.append([i,t,round(p,8)])
            answer=publish('fill',pos,32,items,fw,rss)
        if answer:
            return answer
        assert len(events)<100
