"""Reproduce construction outputs and aggregate masked review labels."""
import csv
import hashlib
import json
import statistics
import sys
from tokenizers import Tokenizer
from data99 import ROOT,Path,sha,cases,read
from learn99 import listing,train
from run99 import ARMS,BASE,MODELS,REPEATS,prompt,digest,recipe
from launch98 import chat

REF='aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4'


def key(i,s):
    return hashlib.sha256(f'99/{i}/{s}'.encode()).hexdigest()[:8]


def load(folder,d):
    meta=json.loads((d/'meta.json').read_text())
    assert meta['lock']==sha(ROOT/'lock.sha256') and meta['base']==BASE
    assert meta['checkpoints']=={k:list(v) for k,v in MODELS.items()}
    for name,checksum in meta['files'].items():
        assert sha(d/name)==checksum
    inputs=cases(folder)
    model=train(read(folder,'train'))
    assert digest(inputs)==meta['case_hash'] and digest(model)==meta['learned']
    rows=[]
    for row in json.loads((d/'cpu.json').read_text()):
        i,m=row['i'],row['method']
        assert len(row['ns'])==REPEATS and min(row['ns'])>0
        text,details=recipe(model,inputs[i]['facts'],m)
        assert row['text']==text and row['details']==details
        rows.append(dict(i=i,m=m,text=text,ms=statistics.median(row['ns'])/1e6,details=details))
    for line in (d/'trace.jsonl').read_text().splitlines():
        r=json.loads(line)
        i,m,a=r['i'],r['method'],r['answer']
        assert a['digest']==hashlib.sha256(chat(m,prompt(inputs[i]['facts']))).hexdigest()
        raw=bytes.fromhex(a['hex'])
        assert a['events'][-1][1]==len(raw) and a['events'][-1][2]<=a['end_ns']
        assert a['stop'] in ('cap','eog') and len(a['events'])<=128
        text=raw.decode(errors='replace').strip()
        rows.append(dict(i=i,m=m,text=text,ms=a['end_ns']/1e6,stop=a['stop']))
    assert len(rows)==len(inputs)*len(ARMS)
    assert {(r['i'],r['m']) for r in rows}=={(i,m) for i in range(len(inputs)) for m in ARMS}
    for r in rows:
        r['key']=key(r['i'],r['text'])
        r['group']=inputs[r['i']]['group']
    return inputs,rows


def hide(inputs,rows):
    for i,task in enumerate(inputs):
        print(i,task['name'],listing(task['facts']).replace('\n',' / '))
        for k,s in sorted({(r['key'],r['text']) for r in rows if r['i']==i and r['m']!='list'}):
            print(k,repr(s))


def review():
    grades={}
    with (ROOT/'review.tsv').open() as f:
        for k,code,note in csv.reader(f,delimiter='\t'):
            assert k not in grades and (code=='+' or (code and set(code)<=set('OXP'))) and note
            grades[k]=(code,note)
    return grades


def summary(rs):
    return dict(n=len(rs),complete=sum('O' not in r['code'] for r in rs),
                literal=sum(r['literal'] for r in rs),wrong=sum('X' in r['code'] for r in rs),
                faithful=sum(r['faithful'] for r in rs),prose=sum('P' not in r['code'] for r in rs),
                pass_count=sum(r['passed'] for r in rs),caps=sum(r.get('stop')=='cap' for r in rs),
                tokens=sum(r['tokens'] for r in rs),median_ms=round(statistics.median(r['ms'] for r in rs),6),
                sum_ms=round(sum(r['ms'] for r in rs),6))


def score(folder,d,ref):
    inputs,rows=load(folder,d)
    assert sha(ref)==REF
    tok=Tokenizer.from_file(str(ref))
    grades=review()
    assert {r['key'] for r in rows if r['m']!='list'}==set(grades)
    for r in rows:
        r['tokens']=len(tok.encode(r['text'],add_special_tokens=False).ids)
        r['literal']=all(s.lower() in r['text'].lower() for a,p,b in inputs[r['i']]['facts'] for s in (a,b) if s)
        r['code'],r['note']=grades[r['key']] if r['m']!='list' else ('P','Lossless record, no prose.')
        r['faithful']=not set(r['code'])&set('OX')
        r['passed']=r['code']=='+' and r.get('stop')!='cap'
    groups={}
    for m in ARMS:
        rs=[r for r in rows if r['m']==m]
        wins={r['i'] for r in rs if r['passed']}
        g=groups[m]=dict(all=summary(rs),authored=summary([r for r in rs if r['i']<24]),
                         pairs=sum(i in wins and i+1 in wins for i in range(0,24,2)))
        for name in ('roles','value','missing','public'):
            g[name]=summary([r for r in rs if r['group']==name])
    return dict(groups=groups,inputs=inputs,rows=rows)


if __name__=='__main__':
    args=list(map(Path,sys.argv[1:]))
    if len(args)==2:
        hide(*load(*args))
    else:
        print(json.dumps(score(*args),ensure_ascii=False,separators=(',',':')))
