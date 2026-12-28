"""Audit time, block boundaries, exact text, leakage indicators and the live gates."""
from live106 import *
from score98 import stream
import re,csv,math

def key(i,text):
    return hashlib.sha256(f'106/{i}/{text.strip()}'.encode()).hexdigest()[:12]


def verify(name):
    for row in (ROOT/(name+'.sha256')).read_text().splitlines():
        expected,filename=row.split()
        assert sha(ROOT.parents[1]/filename)==expected,filename


def validate(r,q,tok,k):
    ids=[t for t,n,ts in r['events']]
    step=interval(r['m'],k)
    assert 0<len(ids)<=CAP and r['stop']==('cap' if len(ids)==CAP else 'eog')
    raw=bytearray()
    last=0
    for t,n,ts in r['events']:
        raw.extend(piece(tok,t))
        assert last<=ts<=r['end_ns'] and n==len(raw)
        last=ts
    assert raw.hex()==r['hex']
    nxt=0
    for j,n,used,y,start,finish,peak in r['calls']:
        assert j==nxt and used==r['prompt']+j and n==(step if j else r['prompt'])
        assert (r['events'][j-1][2] if j else 0)<=start<finish<=r['end_ns']
        if j<len(ids):
            assert y==ids[j] and finish<=r['events'][j][2]
        else:
            assert y==-1 and j==len(ids) and r['stop']=='eog'
        nxt+=step
    assert nxt==((len(ids)+step-1)//step)*step+(step if r['stop']=='eog' else 0)
    assert 0<r['prompt']<=256
    return raw.decode('utf8','replace')


def records(d,ref):
    assert sha(ref)==REF
    meta=json.loads((d/'meta.json').read_text())
    assert meta['base']==BASE and meta['fit']==sha(d/'fit.json') and meta['model']==MODEL
    assert meta['lock']==sha(ROOT/'lock.sha256')
    assert sha(d/'live.jsonl')==meta['files']['live.jsonl']
    for name in ['budget','train','design','lock']:
        verify(name)
    tok=Tokenizer.from_file(str(ref))
    k=decide(d/'sweep.json')[1]
    qs=requests()
    rows=[]
    for line,(i,m) in zip((d/'live.jsonl').read_text().splitlines(),jobs(k),strict=True):
        r=json.loads(line)
        assert (r['i'],r['m'])==(i,m)
        text=validate(r,qs[i],tok,k)
        rows.append(dict(**r,text=text,key=key(i,text)))
    return rows,tok,k


def words(t):
    return re.findall(r"[^\W_]+",t.casefold())


def windows(w):
    return [tuple(w[j:j+4]) for j in range(len(w)-3)]


def covered(w,grams):
    found=set()
    for j,g in enumerate(windows(w)):
        if g in grams:
            found.update(range(j,j+4))
    return len(found)


def summary(rows):
    n=len(rows)
    def total(name):
        return sum(r[name] for r in rows)
    def median(name):
        return statistics.median(r[name] for r in rows)
    def quant(name,p):
        return sorted(r[name] for r in rows)[math.ceil(n*p)-1]
    sec=total('end_ms')/1000
    return dict(n=n,passes=total('accepted'),content=total('content'),pairs=sum(all(r['accepted'] for r in rows if r['i']//2==a) for a in {r['i']//2 for r in rows}),
                smooth=total('smooth'),capped=sum(r['stop']=='cap' for r in rows),
                native=total('native'),visible=total('visible'),seconds=sec,whole=total('visible')/sec,
                median_raw=median('raw'),fast=sum(r['raw']>=100 for r in rows),qualified=quant('qualified',.1),
                median_first_ms=median('first_ms'),p95_first_ms=quant('first_ms',.95),peak_gap_ms=max(r['gap_ms'] for r in rows),
                lexical=total('lexical'),request=total('request'),training=total('training'),outside=total('outside'),
                calls=total('count'),guide_s=total('guide_ms')/1000,refresh_s=total('refresh_ms')/1000,
                high_kib=max(r['high_kib'] for r in rows))


def score(d,ref,h):
    records_,tok,k=records(d,ref)
    assert sha(h)==TRAIN
    z=read(h)
    training=set()
    for q in np.unique(z['q']):
        training.update(windows(words(tok.decode(z['t'][z['q']==q].tolist()))))
    data=list(csv.reader((ROOT/'review.tsv').read_text().splitlines(),delimiter='\t'))
    review={a:(b=='1',why) for a,b,why in data if b in ('1','0') and why.strip()}
    assert set(review)=={r['key'] for r in records_} and len(data)==len(review)
    rows=[]
    for r in records_:
        i,m,text=r['i'],r['m'],r['text']
        ok,why=review[r['key']]
        valid=text.encode().hex()==r['hex']
        aligned=r if valid else dict(r,hex=text.encode().hex(),events=[[0,len(bytes.fromhex(r['hex'])[:n].decode(errors='replace').encode()),t] for _,n,t in r['events']])
        v=stream(aligned,tok)
        clean=bool(text.strip()) and not re.search(r'\n\s*\n',text.strip()) and v['words']<=60
        accepted=bool(ok and clean and valid and r['stop']=='eog')
        w=words(text)
        ask=set(windows(words(requests()[i])))
        calls=r['calls']
        times=[(b-a)/1e6 for _,_,_,_,a,b,_ in calls]
        rows.append(dict(i=i,m=m,key=r['key'],text=text,content=ok,why=why,clean=bool(clean),valid=valid,
                         accepted=accepted,qualified=v['raw'] if accepted and v['smooth'] else 0.,
                         lexical=len(w),request=covered(w,ask),training=covered(w,training),
                         outside=len(w)-covered(w,ask|training),count=len(calls),guide_ms=sum(times),
                         refresh_ms=sum(times[1:]),high_kib=max(a[-1] for a in calls),**v))
    groups={m:summary([r for r in rows if r['m']==m]) for m in NAMES if any(r['m']==m for r in rows)}
    probe=json.loads((d/'probe.json').read_text())['test']['results']
    def gain(metric):
        return probe['guided_'+metric]['late']['rate']-max(probe[c+'_'+metric]['late']['rate'] for c in ('zero','wrong'))
    g=groups['guided']
    gates=dict(prefix=gain('prefix')>=.05,feedback=gain('feedback')>0,quality=g['passes']>=max(6,groups['direct']['passes']),
               pairs=g['pairs']>=3,speed=g['qualified']>=100)
    return dict(k=k,groups=groups,gates=gates,rows=rows)


if __name__=='__main__':
    if len(sys.argv)==3:
        rows,_,_=records(*map(Path,sys.argv[1:]))
        for i,key_,s in sorted(set((r['i'],r['key'],r['text'].strip()) for r in rows)):
            print(i,key_,repr(s))
    else:
        print(json.dumps(score(*map(Path,sys.argv[1:])),ensure_ascii=False,separators=(',',':')))
