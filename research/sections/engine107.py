"""A round of concurrent predictions produces at most one ordered delivery."""
from pathlib import Path
from time import perf_counter_ns as now
import json,hashlib,random,sys,subprocess,contextlib,platform
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'writers'))
from launch98 import sha,MODELS
BASE='215d17ec3da584b6066e9592af16f77b330d1b7b'
SMALL='9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031'
LARGE=MODELS['q'][-1]
EXE=Path('build-stage2/out/sections')
ARMS=['direct','serial','batch','large']
GOAL=('Write a practical message for the people described below. Use only the supplied facts. '
      'The latest update takes priority. Use four short paragraphs in this order. '
      'First give the decision and reason. Second explain the timing and place. '
      'Third assign the work to the right people. Fourth explain the fallback and when to use it. '
      'Aim for 25 to 40 words per paragraph. Avoid repetition. No headings, lists or greeting.')
FOCUS=['the decision and reason','the timing and place','who will do the work','the fallback and its trigger']


def chat(s,large=False):
    return ('<|im_start|>user\n'+s+'<|im_end|>\n<|im_start|>assistant\n'+('' if large else '<think>\n\n</think>\n\n')).encode()


def prompts(request,arm):
    common=GOAL+'\n'+request+'\n'
    if arm in ('direct','large'):
        return [chat(common+'Write the full message now. Separate paragraphs with a blank line.',arm=='large')]
    return [chat(common+'Write ONLY paragraph '+str(j+1)+' about '+topic+'. Return its text alone, without a label.') for j,topic in enumerate(FOCUS)]


class Ordered:
    def __init__(self,n,cap):
        self.data=[bytearray() for _ in range(n)]
        self.tokens=[0]*n
        self.status=['']*n
        self.visible=bytearray()
        self.front=0
        self.cap=cap
        self.sent=[0]*n

    def add(self,rows):
        for i,y,piece in rows:
            assert not self.status[i]
            if y==-1:
                assert piece==b''
                self.status[i]='eog'
            else:
                assert y>=0
                self.tokens[i]+=1
                self.data[i].extend(piece)
                if self.tokens[i]==self.cap:
                    self.status[i]='cap'
        old=len(self.visible)
        while self.front<len(self.data):
            i=self.front
            if self.sent[i]<len(self.data[i]):
                if self.visible and not self.sent[i]:
                    self.visible.extend(b'\n\n')
                self.visible.extend(self.data[i][self.sent[i]:])
                self.sent[i]=len(self.data[i])
            if not self.status[i]:
                break
            self.front+=1
        return len(self.visible)-old


def parse(line):
    return [(int(i),int(y),bytes.fromhex(b)) for i,y,b in (item.split(':') for item in line.split()[1:])]


def run(proc,arm,source,cap,mode=None):
    start=now()
    p=prompts(source,arm) if isinstance(source,str) else source
    mode=mode or ('S' if arm=='serial' else 'B')
    header=f'{"l" if arm=="large" else "s"} {mode} {cap} {len(p)}\n'.encode()
    req=header+b''.join(str(len(s)).encode()+b'\n'+s for s in p)
    proc.stdin.write(req)
    proc.stdin.flush()
    line=proc.stdout.readline().split()
    assert line[0]==b'prompt',line
    common,*sizes=map(int,line[1:])
    buf=Ordered(len(p),cap)
    rounds=[]
    events=[]
    while True:
        line=proc.stdout.readline().decode().rstrip('\n')
        tick=now()-start
        if line.startswith('end '):
            peak=int(line.split()[1])
            break
        assert line.startswith('round '),line
        rows=parse(line)
        if buf.add(rows):
            events.append([len(rounds),len(buf.visible),now()-start])
        rounds.append([tick,line[6:]])
    end=now()-start
    assert buf.front==len(p)
    return dict(m=arm,mode=mode,cap=cap,common=common,sizes=sizes,digest=[hashlib.sha256(s).hexdigest() for s in p],
                rounds=rounds,events=events,hex=buf.visible.hex(),status=buf.status,end_ns=end,kib=peak)


@contextlib.contextmanager
def backend(a,b,log):
    assert sha(a)==SMALL and sha(b)==LARGE
    with log.open('xb') as f,subprocess.Popen([EXE,a,b],stdin=-1,stdout=-1,stderr=f) as child:
        try:
            assert child.stdout.readline()==b'ready\n'
            yield child
        finally:
            child.stdin.close()
        assert child.wait()==0


def diagnostic(a,b,d):
    warm=chat('Write one sentence about trees.')
    control=[chat('Answer with just the name of this colour in uppercase. The colour is '+c+'.') for c in ['red','blue','green','pink']]
    other=control[:]
    other[2]=chat('Answer with just the name of this colour in uppercase. The colour is gold.')
    with backend(a,b,d/'calibrate.log') as child:
        run(child,'direct',[warm],8)
        out=[run(child,m,p,10) for m,p in [('serial',control),('batch',control),('batch',other)]]
        print([bytes.fromhex(r['hex']) for r in out],flush=True)
        (d/'control.json').write_text(json.dumps(out)+'\n')
        order=[(n,j) for n in (1,2,4,8,16) for j in range(3)]
        random.Random(107).shuffle(order)
        rows=[]
        for n,j in order:
            p=[chat('Write a paragraph about a different aspect of the ocean. Topic number '+str(i+1)+'.') for i in range(n)]
            r=run(child,'batch',p,33,'F')
            stamps=[t for t,s in r['rounds']]
            assert len(stamps)==33
            rows.append(dict(n=n,j=j,ns=stamps,common=r['common'],sizes=r['sizes'],end_ns=r['end_ns']))
            print(n,j,round(n*32e9/(stamps[-1]-stamps[0]),2),flush=True)
    (d/'calibration.json').write_text(json.dumps(dict(binary=sha(EXE),rows=rows))+'\n')


if __name__=='__main__':
    diagnostic(*map(Path,sys.argv[1:]))
