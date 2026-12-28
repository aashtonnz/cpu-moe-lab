"""Real-time greedy rollout plus an isolated prefix diagnostic after the timed run."""
from learn106 import *
import platform
sys.path.insert(0,str(ROOT.parent/'writers'))
from score98 import ALPHABET

CAP=96
NAMES=['direct','guided','zero','wrong','often']


def cases():
    return json.loads((ROOT/'tasks.json').read_text())


def requests():
    return [t['base']+' '+edit+' '+t['task'] for t in cases() for edit in t['versions']]


def jobs(k):
    lst=[(i,m) for i in range(len(requests())) for m in NAMES if k!=2 or m!='often']
    random.Random(10612).shuffle(lst)
    return lst


def piece(tok,y):
    return bytes(ALPHABET[c] for c in tok.id_to_token(y))


def donor(i,pos,n):
    return (i*337+pos*41+29)%n


def interval(m,k):
    return {'often':2,'direct':1}.get(m,k)


@torch.inference_mode()
def write(ask,net,tok,bank,k,i,question,m,cap=CAP):
    begin=clock()
    step=interval(m,k)
    calls=[]
    events=[]
    visible=bytearray()
    block=[]
    stop='cap'
    for j in range(cap):
        if j%step==0:
            t=clock()
            y,x,n,used,peak=ask(block if j else question,m!='direct')
            end=clock()
            calls.append([j,n,used,y,t-begin,end-begin,peak])
            if j==0:
                prompt=n
            assert used==prompt+j
            if y<0:
                stop='eog'
                break
            block=[]
        else:
            if j%step==1:
                if m=='wrong':
                    x=bank[donor(i,j-1,len(bank))]
                h=net.begin(torch.from_numpy(x).view(1,-1),float(m!='zero'))
            last=net.encode(torch.tensor([[block[-1]]]))
            logits,h=net(last,h)
            y=int(net.ids[logits[0,0].argmax()])
        block.append(y)
        visible.extend(piece(tok,y))
        events.append([y,len(visible),clock()-begin])
    total=clock()-begin
    return dict(i=i,m=m,prompt=prompt,stop=stop,end_ns=total,hex=visible.hex(),events=events,calls=calls)


def deployment(model,h,ref,d):
    assert sha(h)==TRAIN and sha(ref)==REF
    net,k=load(d)
    bank=read(h)['x'].copy()
    tok=Tokenizer.from_file(str(ref))
    questions=requests()
    meta=dict(base=BASE,binary=sha(EXE),model=MODEL,training=TRAIN,ref=REF,threads=4,
              accelerator=None,seed=10612,cap=CAP,python=platform.python_version(),
              lock=sha(ROOT/'lock.sha256'),fit=sha(d/'fit.json'),platform=platform.platform())
    answers={}
    t=clock()
    with server(model,d/'guide.log') as ask:
        meta['guide_start_ns']=clock()-t
        for m in ['direct','guided']:
            write(ask,net,tok,bank,k,0,'Explain why a mirror reflects light.',m,20)
        with (d/'live.jsonl').open('x') as out:
            for idx,(i,m) in enumerate(jobs(k)):
                r=write(ask,net,tok,bank,k,i,questions[i],m)
                if m=='direct':
                    answers[i]=[a[0] for a in r['events']]
                print(json.dumps(r,separators=(',',':')),file=out,flush=True)
                print('Live',idx+1,round(r['end_ns']/1e9,2),flush=True)
        # Materialize only the vector just before each direct answer token.
        # Every individual decode sees exclusively the prompt or one prior token.
        states=[]
        anchors=[]
        for i,q in enumerate(questions):
            seq=answers[i]
            for j,y in enumerate(seq):
                token,x,n,used,_=ask(q if j==0 else [seq[j-1]])
                if not j:
                    initial=n
                assert used==initial+j and np.isfinite(x).all()
                states.append(x)
                anchors.append([i,j,token,y])
            print('Diagnostic',i+1,flush=True)
        np.save(d/'prefix.npy',np.stack(states),allow_pickle=False)
        (d/'anchors.json').write_text(json.dumps(anchors)+'\n')
    meta['files']={f:sha(d/f) for f in ['live.jsonl','prefix.npy','anchors.json']}
    (d/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')


if __name__=='__main__':
    deployment(*map(Path,sys.argv[1:]))
