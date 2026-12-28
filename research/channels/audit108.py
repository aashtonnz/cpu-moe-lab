"""Verify data integrity and reconstruct identity-blind messages."""
from live108 import *
import statistics,math,csv,re
from score98 import REF,stream,Tokenizer


def verify(name):
    for line in (ROOT/(name+'.sha256')).read_text().splitlines():
        digest,file=line.split()
        assert sha(ROOT.parents[1]/file)==digest,file


def key(i,s):
    return hashlib.sha256(f'108/{i}/{s.strip()}'.encode()).hexdigest()[:12]


def check(r,prompt):
    assert r['digest']==hashlib.sha256(chat(prompt,r['m']=='qwen')).hexdigest()
    assert 0<r['prompt']<=256
    assert r['stop'] in ('cap','eog')
    assert len(r['events'])<=r['cap'] and (r['stop']=='cap')==(len(r['events'])==r['cap'])
    assert r['steps']==len(r['events'])+int(r['stop']=='eog')
    n=t=0
    for y,b,ts in r['events']:
        assert y>=0 and n<=b and t<=ts<=r['end_ns']
        n,t=b,ts
    assert 0<=r['selector_ns']<=r['end_ns']
    assert n==len(bytes.fromhex(r['hex']))


def records(d):
    for name in ('fit','design','lock'):
        verify(name)
    info=json.loads((d/'meta.json').read_text())
    assert info['lock']==sha(ROOT/'lock.sha256') and info['base']==BASE
    assert sha(d/'fit.json')==info['fit']==sha(ROOT/'recorded/fit.json')
    fit=json.loads((d/'fit.json').read_text())
    assert fit['model']==SMALL and fit['binary']==info['binary'] and info['large']==QWEN
    for f in ['live.jsonl','weights.json']:
        assert sha(d/f)==info['files'][f]
    assert sha(d/'weights.json')==sha(ROOT/'recorded/weights.json')
    q=questions()
    groups,order=jobs()
    obj={}
    for line,(m,i) in zip((d/'live.jsonl').read_text().splitlines(),[(m,i) for m in groups for i in order],strict=True):
        r=json.loads(line)
        assert (r['m'],r['i'])==(m,i)
        assert r['cap']==(96 if items()[i//2]['write'] else 12)
        check(r,q[i])
        obj[m,i]=r
    return obj


def text(r):
    return bytes.fromhex(r['hex']).decode(errors='replace')


if __name__=='__main__':
    msgs=set()
    for (m,i),r in records(Path(sys.argv[1])).items():
        if items()[i//2]['write']:
            msgs.add((i,key(i,text(r)),text(r).strip()))
    for i,k,s in sorted(msgs):
        print(i,k,repr(s))
