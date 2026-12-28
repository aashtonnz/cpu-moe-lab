"""Ordered client streams and exposure to model weights."""
from audit108 import *


def gradefile():
    out={}
    for k,flags,note in csv.reader((ROOT/'review.tsv').read_text().splitlines(),delimiter='\t'):
        assert k not in out and re.fullmatch('[01]{2}',flags) and note.strip()
        out[k]=(flags,note)
    return out


def assess(r,tok,grades):
    i=r['i']
    t=items()[i//2]
    s=text(r)
    valid=s.encode().hex()==r['hex']
    aligned=dict(r)
    if not valid:
        raw=bytes.fromhex(r['hex'])
        aligned['hex']=s.encode().hex()
        aligned['events']=[[y,len(raw[:n].decode(errors='replace').encode()),ns] for y,n,ns in r['events']]
    v=stream(aligned,tok)
    k=key(i,s)
    expected=t['keys'][i%2]
    if t['write']:
        flags,why=grades[k]
        facts,prose=[c=='1' for c in flags]
        form=35<=v['words']<=60 and not re.search(r'\n\s*\n',s.strip())
    else:
        facts=s.strip().upper()==expected
        form=s.strip()==expected
        prose=True
        why='Expected '+expected+'.'
    ok=bool(valid and facts and form and prose and r['stop']=='eog')
    charged=v['raw'] if ok and v['smooth'] and t['write'] else 0.
    return dict(i=i,m=r['m'],text=s,key=k,write=t['write'],form=form,valid=valid,facts=facts,prose=prose,
                accepted=ok,why=why,qualified=charged,select_ms=r['selector_ns']/1e6,steps=r['steps'],**v)


def summarize(rows):
    dec=[r for r in rows if not r['write']]
    msg=[r for r in rows if r['write']]
    def total(k,rs=rows):
        return sum(r[k] for r in rs)
    def metric(k,rs=msg):
        return statistics.median(r[k] for r in rs)
    def pairs(rs):
        return sum(all(v['accepted'] for v in rs if v['i']//2==j) for j in {r['i']//2 for r in rs})
    return dict(accepted=total('accepted'),dec=total('accepted',dec),fold=sum(r['facts'] and r['valid'] and r['stop']=='eog' for r in dec),
                pairs=pairs(dec),msg=total('accepted',msg),both=pairs(msg),facts=total('facts',msg),form=total('form',msg),
                cap=sum(r['stop']=='cap' for r in rows),seconds=total('end_ms')/1000,write_s=total('end_ms',msg)/1000,
                median_raw=metric('raw'),first_ms=metric('first_ms'),p95_first_ms=max(r['first_ms'] for r in msg),
                p10=min(r['qualified'] for r in msg),smooth=total('smooth',msg),
                whole=total('visible',msg)*1000/total('end_ms',msg),visible=total('visible',msg),native=total('native',msg),
                select_ms=total('select_ms'),per_call=total('select_ms')/len(rows),
                per_later=total('select_ms')/(total('steps')-len(rows)))


def timing(d):
    lines=(d/'speed.txt').read_text().splitlines()
    x={}
    for line,(rep,j) in zip(lines,[(r,(r+i)%3) for r in range(3) for i in range(3)],strict=True):
        a,b,ns,*choices=map(int,line.split())
        assert len(choices)==128 and (a,b)==(rep,j) and ns>0 and min(choices)>=0
        x[a,b]=(128e9/ns,choices)
    out={}
    for j,m in enumerate(['dense','p75','p25']):
        rates=[x[r,j][0] for r in range(3)]
        same=[sum(a==b for a,b in zip(x[r,j][1],x[r,0][1])) for r in range(3)]
        out[m]=dict(rates=rates,median=statistics.median(rates),agree=same,repeat=all(x[r,j][1]==x[0,j][1] for r in range(3)))
    return out


def score(d,ref):
    assert sha(ref)==REF
    tok=Tokenizer.from_file(str(ref))
    gs=gradefile()
    raw=records(d)
    rows=[assess(r,tok,gs) for r in raw.values()]
    assert set(gs)=={r['key'] for r in rows if r['write']}
    groups={m:summarize([r for r in rows if r['m']==m]) for m in ARMS}
    match={}
    for m in ARMS:
        base='p25' if m=='masked' else 'dense'
        def tokens(r):
            return [v[0] for v in r['events']]+[r['stop']]
        match[m]=dict(base=base,identical=[i for i in range(len(questions())) if tokens(raw[base,i])==tokens(raw[m,i])])
    energy=json.loads((ROOT/'energy.json').read_text())['25']['means']
    b=json.loads((d/'fit.json').read_text())['models']['25']
    sizes=dict(dense=b['total'],other=b['other'],p25=b['remain'],p75=b['other']+b['ffn']*.75,
               prompt=b['other']+b['ffn']*(.5+energy['prompt_blocks'])/3,
               current=b['other']+b['ffn']*(2+energy['current_blocks'])/3)
    budget={k:dict(bytes=x,gb_s=x/1e7,ms_at_24_2=x/24.20e6) for k,x in sizes.items()}
    def quality(m):
        g=groups[m]
        return g['dec']>=10 and g['msg']>=3 and g['accepted']>=max(groups[b]['accepted'] for b in ['dense','qwen'])-1
    gates={m:quality(m) and groups[m]['p10']>=100 for m in ['p25','p75']}
    gates['prompt']=quality('prompt') and energy['prompt']>=.90 and budget['prompt']['ms_at_24_2']<10
    return dict(groups=groups,match=match,timing=timing(d),budget=budget,gates=gates,rows=rows)


if __name__=='__main__':
    print(json.dumps(score(*map(Path,sys.argv[1:])),separators=(',',':'),ensure_ascii=False))
