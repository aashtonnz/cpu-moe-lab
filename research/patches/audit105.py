"""Verify literal patch semantics, byte locations, native stream and irrevocable deliveries."""
from run105 import *
from tokenizers import Tokenizer
from score98 import REF
import csv

def key(i,text):
    return hashlib.sha256(f'105/{i}/{text.strip()}'.encode()).hexdigest()[:12]


def anonymous(d):
    messages=set()
    for r in map(json.loads,(d/'trace.jsonl').read_text().splitlines()):
        t=bytes.fromhex(r['hex']).decode(errors='replace').strip()
        messages.add((r['i'],key(r['i'],t),t))
    return sorted(messages)


def verify(name):
    for line in (ROOT/(name+'.sha256')).read_text().splitlines():
        digest,file=line.split()
        assert sha(ROOT.parents[1]/file)==digest,file


def check(r,c):
    out=bytes.fromhex(r['hex'])
    events=r['events']
    t=size=0
    for n,ns in events:
        assert size<n and t<=ns<=r['end_ns']
        size,t=n,ns
    assert size==len(out) and r['end_ns']>0
    if r['m']=='copy':
        assert r['stop']=='copy' and len(events)==1 and out==' '.join(c['draft']).encode()
        return
    m,mode=r['m'].split('_')
    assert hashlib.sha256(chat(m,body(c,mode))).hexdigest()==r['digest']
    assert 0<r['prompt']<=2048-384
    assert r['stop'] in ['eog','cap'] and len(r['native'])<=384 and (r['stop']=='cap')==(len(r['native'])==384)
    data=bytes.fromhex(r['model_hex'])
    written=bytearray()
    schedule=[]
    def emit(blob):
        if blob:
            written.extend(blob)
            schedule.append((len(written),when))
    editor=Editor(c['draft'],emit)
    last=when=0
    for token,n,ns in r['native']:
        assert token>=0 and last<=n and when<=ns<=r['pipe_ns']<=r['end_ns']
        when=ns
        chunk=data[last:n]
        if mode=='patch':
            editor.feed(chunk)
        else:
            emit(chunk)
        last=n
    assert len(data)==last
    when=r['pipe_ns']
    if mode=='patch':
        for k,v in editor.finish().items():
            assert r[k]==v
        if not r['error']:
            table=dict(r['ops'])
            assert len(table)==len(r['ops'])
            original=c['draft']
            result=[table[0]] if 0 in table else [table.get(i,t) for i,t in enumerate(original,1) if table.get(i)!='-']
            assert out==' '.join(result).encode()
            assert r['kept']==([] if 0 in table else [i for i in range(1,len(original)+1) if i not in table])
    else:
        assert out==data and not r['error'] and not r['kept']
    assert written==out
    for (n,t),(length,trigger) in zip(events,schedule,strict=True):
        assert n==length and t>=trigger


def records(d):
    verify('design')
    verify('lock')
    meta=json.loads((d/'meta.json').read_text())
    assert meta['base']==BASE and sha(ROOT/'lock.sha256')==meta['lock']
    assert meta['models']=={k:list(v) for k,v in MODELS.items()}
    assert meta['trace']==sha(d/'trace.jsonl')
    rows=list(map(json.loads,(d/'trace.jsonl').read_text().splitlines()))
    assert [(r['i'],r['m']) for r in rows]==jobs()
    cs=requests()
    for r in rows:
        check(r,cs[r['i']])
    return rows


if __name__=='__main__':
    d=Path(sys.argv[1])
    if len(sys.argv)>2 and sys.argv[2]=='list':
        for i,k,t in anonymous(d):
            print(i,k,repr(t))
    else:
        print('Streams verified',len(records(d)))
