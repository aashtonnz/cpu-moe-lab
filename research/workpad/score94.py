"""Trace verification and scoring for the CPU arithmetic study."""
import csv
import json
import hashlib
import re
from pathlib import Path
from statistics import median
import sys
from tokenizers import Tokenizer
from jobs94 import HERE,ARMS,MODELS,sha,cases,jobs,prepare
from blind94 import key
from extra94 import extra_jobs,extra_prepare

TOKENIZER='aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4'
GROUPS=['all','amounts','context','limits','unknown','relevant','risky','missing']
RISKY={10,11,17,18,19,20,22}
MISSING={14,15}
CLEAN=re.compile(r'\byes\s*[,/]\s*no\b|\bwork\s+note\b',re.I)


def parse(d,tok,plain=False):
    if plain:
        assert (d/"extra.sha256").read_text().strip()==sha(HERE/"extra.lock")
    meta=json.loads((d/'meta.json').read_text())
    assert meta['lock']==sha(HERE/'lock.sha256')
    assert meta['models']=={k:list(v) for k,v in MODELS.items()}
    assert sha(tok)==TOKENIZER
    tokenizer=Tokenizer.from_file(str(tok))
    rows={}
    for line,(tag,i,m,q,extra) in zip((d/'trace.jsonl').read_text().splitlines(),extra_jobs() if plain else jobs(),strict=True):
        trace=json.loads(line)
        note,raw=(extra_prepare if plain else prepare)(m,q,extra)
        assert note==trace['note'] and trace['prompt']==hashlib.sha256(raw).hexdigest()
        name,n,stop,ms,peak,hext,events=trace['line'].split('\t')
        assert tag==name==trace['tag'] and (i,m) not in rows
        elapsed=trace['total_ns']/1e6
        setup=trace['setup_ns']/1e6
        ms=float(ms)
        assert 0<ms<=elapsed and 0<setup<elapsed and ms+setup<=elapsed+1e-4
        data=bytes.fromhex(hext)
        text=data.decode('utf8',errors='replace')
        ticks=[]
        positions=[]
        for x in events.strip(',').split(',') if events else []:
            ident,end,t=x.split(':')
            assert int(ident)>=0 and 0<=int(end)<=len(data)
            ticks.append(float(t))
            positions.append(int(end))
        assert ticks==sorted(ticks) and positions==sorted(positions)
        assert (not ticks and not data) or (0<ticks[0]<=ticks[-1]<=ms and positions[-1]==len(data))
        assert len(ticks)<=96 and stop==('cap' if len(ticks)==96 else 'eog')
        if i<0: continue
        v=tokenizer.encode(text,add_special_tokens=False).ids
        assert tokenizer.decode(v,skip_special_tokens=False)==text
        rows[i,m]=dict(key=key(i,data),text=text,note=note,stop=stop,elapsed=elapsed,setup=setup,
                       model=ms,prompt=int(n),native=len(ticks),visible=len(v),peak=int(peak))
    assert len(rows)==(72 if plain else 144)
    return rows


def book(path,rows):
    with path.open() as f:
        table=list(csv.DictReader(f,delimiter='\t'))
    marks={row['key']:row for row in table}
    assert len(table)==len(marks) and set(marks)=={x['key'] for x in rows.values()}
    for k,v in marks.items():
        assert v['choice'] in ['Y','N','U','?'] and v['order'] in ['R','D','-']
        assert v['reason'] in ['0','1'] and v['comment']
    return marks


def grade(rows,marks,arms=ARMS):
    records=[]
    tests=cases()
    for i,test in enumerate(tests):
        answers={}
        for m in arms:
            r=rows[i,m]
            mark=marks[r['key']]
            choice=mark['choice']
            decision=choice==test['answer']
            full=decision and mark['reason']=='1' and r['stop']=='eog' and bool(r['text'].strip())
            clean=not bool(CLEAN.search(r['text']))
            answers[m]=dict(**r,choice=choice,comment=mark['comment'],order=mark['order'],
                            decision=decision,full=full,strict=full and clean,clean=clean,
                            other=choice==tests[i^1]['answer'])
        records.append(dict(**test,i=i,kind='risky' if i in RISKY else 'missing' if i in MISSING else 'relevant',
                            methods=answers))
    return records


def stats(records,m):
    a=[r['methods'][m] for r in records]
    ids={r['i'] for r in records}
    passed={r['i'] for r in records if r['methods'][m]['full']}
    strict={r['i'] for r in records if r['methods'][m]['strict']}
    pairs=lambda s:sum(i%2==0 and i+1 in s for i in s)
    count=lambda k:sum(x[k] for x in a)
    elapsed=count('elapsed')/1000
    return dict(n=len(a),choices=count('decision'),full=count('full'),strict=count('strict'),
                possible_pairs=pairs(ids),pairs=pairs(passed),strict_pairs=pairs(strict),
                wrong_variant=count('other'),unclear=sum(x['choice']=='?' for x in a),
                reason_first=sum(x['order']=='R' for x in a),noise=len(a)-count('clean'),
                cut=sum(x['stop']=='cap' for x in a),seconds=round(elapsed,5),
                setup_ms=round(count('setup'),4),model_s=round(count('model')/1000,5),
                visible=count('visible'),native=count('native'),prompt=count('prompt'),
                visible_s=round(count('visible')/elapsed,3),per_min=round(count('full')*60/elapsed,3),
                median_ms=round(median(x['elapsed'] for x in a),3))


def summarize(records):
    groups={}
    for g in GROUPS:
        subset=[r for r in records if g in ('all',r['kind'],r['group']) or
                (g=='unknown' and r['answer']=='U')]
        groups[g]={m:stats(subset,m) for m in ARMS}
    a=groups['all']
    gates={}
    for m in 'AG':
        gates[m]=dict(gain=a[m]['full']>=a['S']['full']+3,pairs=a[m]['pairs']>=a['S']['pairs']+2)
    gates['A'].update(unknown=all(not r['methods']['S']['full'] or r['methods']['A']['full']
                                  for r in records if r['answer']=='U'),
                      large=a['A']['pairs']>=a['B']['pairs']-1,
                      time=a['A']['seconds']<=0.8*a['B']['seconds'],
                      rate=a['A']['per_min']>=a['S']['per_min'])
    changes={}
    for m in ARMS:
        pairs_=[(r['methods']['S'],r['methods'][m]) for r in records]
        changes[m]=dict(gained=sum(not s['full'] and x['full'] for s,x in pairs_),
                        lost=sum(s['full'] and not x['full'] for s,x in pairs_),
                        new_other=sum(not s['other'] and x['other'] for s,x in pairs_),
                        exact=sum(s['text']==x['text'] for s,x in pairs_))
    return dict(groups=groups,gates=gates,changes=changes,records=records)


def result(d,tok,review=HERE/'review.tsv'):
    rows=parse(d,tok)
    plain=parse(d/'plain',tok,True)
    marks=book(review,{**rows,**{(i,m.lower()):v for (i,m),v in plain.items()}})
    main=summarize(grade(rows,marks))
    alt=grade(plain,marks,'SAG')
    main['plain']=dict(stats={m:stats(alt,m) for m in 'SAG'},
                       replies=[r['methods'] for r in alt])
    def assess(records,ids):
        subset=[records[i]['methods'] for i in ids]
        totals={m:sum(row[m]['full'] for row in subset) for m in 'SAG'}
        totals.update(gold_fixes=sum(row['G']['full'] and not row['A']['full'] for row in subset),
                      gold_loses=sum(not row['G']['full'] and row['A']['full'] for row in subset),
                      both_wrong=sum(not row['G']['full'] and not row['A']['full'] for row in subset))
        return totals
    for r,trial in [(main['records'],main),(alt,main['plain'])]:
        trial['diagnosis']={g:assess(r,[x['i'] for x in r if g in ('all',x['kind']) or
                                         (g=='unknown' and x['answer']=='U')])
                            for g in ['all','relevant','risky','missing','unknown']}
    return main


if __name__=='__main__':
    d,tok,out=map(Path,sys.argv[1:4])
    review=Path(sys.argv[4]) if len(sys.argv)>4 else HERE/'review.tsv'
    data=result(d,tok,review)
    alt=data.pop('plain')
    out.mkdir(exist_ok=True,parents=True)
    for name,payload in [('results',data),('plain',alt)]:
        (out/(name+'.json')).write_text(json.dumps(payload,ensure_ascii=False,separators=(',',':'))+'\n')
