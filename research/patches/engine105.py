"""Stream the model's edits. Only bounded, ordered literal replacements are recognized."""
from pathlib import Path
import sys,json,re,hashlib
from time import perf_counter_ns as now
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'writers'))
from launch98 import MODELS,EXE,sha,chat

RULES=('Produce one connected paragraph of 95 to 160 words. Use no headings or lists. '
       'Keep all required facts accurate and do not invent details. The update overrides the draft.')
DIRECT='Write the finished paragraph only. Do not print the draft numbers or explain your changes.'
PATCH=('Output only an edit script. Omit unchanged sentences. For each changed sentence write one line '
       'with its number, a vertical bar, and the complete new text. For example, 3|We will meet on Monday. '
       'Use increasing numbers and no duplicates. To delete a sentence write its number followed by |-. '
       'To rewrite everything instead, output a single line starting with 0| and the new paragraph. '
       'No other text. Only the finished paragraph after edits must meet the word target.')


def body(case,mode):
    numbered='\n'.join(f'{i}. {s}' for i,s in enumerate(case['draft'],1))
    return '\n'.join([RULES,'Draft:',numbered,'Update: '+case['update'],'Task: '+case['brief'],
                      DIRECT if mode=='direct' else PATCH])


class Editor:
    def __init__(self,source,emit):
        self.source=source
        self.emit=emit
        self.pending=bytearray()
        self.last=0
        self.sent=False
        self.all=False
        self.error=''
        self.ops=[]
        self.kept=[]

    def write(self,fragments):
        if not fragments:
            return
        self.emit(((' ' if self.sent else '')+' '.join(fragments)).encode())
        self.sent=True

    def keep(self,n):
        self.kept.extend(range(self.last+1,n+1))
        return self.source[self.last:n]

    def line(self,raw):
        if self.error or not raw.strip():
            return
        try:
            s=raw.decode().strip()
        except UnicodeDecodeError:
            self.error='Invalid UTF-8'
            return
        match=re.fullmatch(r'([0-9]{1,3})\s*\|\s*([^|]+)',s)
        if not match or not match[2].strip():
            self.error='Invalid edit record'
            return
        i,x=int(match[1]),match[2].strip()
        if self.all or i>len(self.source) or (i<=self.last and (i or self.ops)):
            self.error='Invalid edit position'
            return
        if i==0 and x=='-':
            self.error='Empty rewrite'
            return
        self.ops.append([i,x])
        if i==0:
            self.all=True
            self.write([x])
        else:
            self.write(self.keep(i-1)+([] if x=='-' else [x]))
            self.last=i

    def feed(self,raw):
        self.pending.extend(raw)
        while b'\n' in self.pending:
            a,_,b=self.pending.partition(b'\n')
            self.line(bytes(a))
            self.pending=b

    def finish(self):
        self.line(bytes(self.pending))
        if not self.error and not self.ops:
            self.error='No edits'
        if not self.error and not self.all:
            self.write(self.keep(len(self.source)))
        if not self.sent and not self.error:
            self.error='Empty output'
        return dict(error=self.error,ops=self.ops,kept=self.kept)


def run(child,case,method):
    start=now()
    shown=bytearray()
    events=[]
    def emit(blob):
        if blob:
            shown.extend(blob)
            events.append([len(shown),now()-start])
    if method=='copy':
        emit(' '.join(case['draft']).encode())
        return dict(hex=shown.hex(),events=events,end_ns=now()-start,stop='copy',error='',
                    ops=[],kept=list(range(1,len(case['draft'])+1)))
    m,mode=method.split('_')
    script=Editor(case['draft'],emit) if mode=='patch' else None
    raw=chat(m,body(case,mode))
    child.stdin.write(f'{m} 384 {len(raw)}\n'.encode()+raw)
    child.stdin.flush()
    model=bytearray()
    native=[]
    while True:
        line=child.stdout.readline()
        ns=now()-start
        if line.startswith(b'end '):
            _,length,stop,kib=line.split()
            break
        if not line:
            raise RuntimeError('Backend stopped')
        token,piece=line.decode().rstrip('\n').split(' ')
        chunk=bytes.fromhex(piece)
        model.extend(chunk)
        native.append([int(token),len(model),ns])
        if script:
            script.feed(chunk)
        else:
            emit(chunk)
    record=script.finish() if script else dict(error='',ops=[],kept=[])
    end=now()-start
    return dict(hex=shown.hex(),events=events,end_ns=end,stop=stop.decode(),**record,
                model_hex=model.hex(),native=native,prompt=int(length),digest=hashlib.sha256(raw).hexdigest(),
                pipe_ns=ns,kib=int(kib))
