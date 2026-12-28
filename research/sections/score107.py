"""Score one ordered message per request. Diagnostic work earns no credit."""
from audit107 import *


def delivery_bound(times,end_ns):
    if not times:
        return None,None
    delay=max(t-i*10_000_000 for i,t in enumerate(times))
    return delay/1e6,max(delay,end_ns-(len(times)-1)*10_000_000)/1e6


def grades():
    result={}
    for k,g,note in csv.reader((ROOT/'review.tsv').read_text().splitlines(),delimiter='\t'):
        assert k not in result and re.fullmatch('[01]{6}',g) and note.strip()
        result[k]=g,note
    return result


def examine(tok,r,trace,reviews):
    raw=bytes.fromhex(r['hex'])
    text=raw.decode(errors='replace')
    valid=text.encode()==raw
    i,m=r['i'],r['m']
    k=key(i,text)
    bits,why=reviews[k]
    decision,place,work,fallback,consistent,prose=[v=='1' for v in bits]
    finished=all(s=='eog' for s in r['status']) and all(s.strip() for s in trace['parts'])
    stop='eog' if finished else 'incomplete'
    events=r['events']
    if not valid:
        events=[[j,len(raw[:n].decode(errors='replace').encode()),t] for j,n,t in events]
    v=stream(dict(hex=text.encode().hex(),events=events,end_ns=r['end_ns'],stop=stop),tok)
    v['native']=sum(map(len,trace['ids']))
    parts=re.split(r'\n\s*\n',text.strip()) if text.strip() else []
    length=100<=v['words']<=160 and v['visible']>=128
    accepted=bits=='111111' and len(parts)==4 and length and finished and valid
    stops=[n for _,n,_ in events]
    times=[events[bisect.bisect_left(stops,n)][2] for n in ends(text,tok)]
    assert len(times)==v['visible']
    ready=sum(t<=2_000_000_000 for t in times)
    ideal_text,ideal=delivery_bound(times,r['end_ns'])
    return dict(i=i,m=m,key=k,text=text,bits=bits,why=why,decision=decision,place=place,work=work,
                fallback=fallback,consistent=consistent,prose=prose,content=bits=='111111',
                accepted=accepted,length=length,paragraphs=len(parts),valid=valid,finished=finished,
                qualified=v['raw'] if accepted and v['smooth'] else 0.,
                backlog=trace['backlog'],held=trace['delayed'],max_wait_ms=trace['max_wait']/1e6,
                prompt=sum(r['sizes'])-r['common']*(len(r['sizes'])-1),saved=r['common']*(len(r['sizes'])-1),
                bytes=len(raw),ready=ready,ideal_text=ideal_text,ideal=ideal,**v)


def stats(rs):
    def total(k):
        return sum(r[k] for r in rs)
    def med(k):
        return statistics.median(r[k] for r in rs)
    def quant(k,p):
        return sorted(r[k] for r in rs)[math.ceil(len(rs)*p)-1]
    sec=total('end_ms')/1e3
    counts={k:total(k) for k in 'decision place work fallback consistent prose content accepted length finished smooth held visible native prompt saved bytes repeats ready'.split()}
    pairs=sum(all(r['accepted'] for r in rs if r['i']//2==j) for j in {r['i']//2 for r in rs})
    return dict(n=len(rs),**counts,pairs=pairs,exact_four=sum(r['paragraphs']==4 for r in rs),
                over_burst=sum(r['largest']>8 for r in rs),stall=sum(r['gap_ms']>250 for r in rs),
                fast=sum(r['raw']>=100 for r in rs),done_at_two=sum(r['end_ms']<=2000 for r in rs),
                early_ideal=sum(r['ideal'] is not None and r['ideal']<=2000 for r in rs),
                worst_queue=max(r['backlog'] for r in rs),longest_ms=max(r['max_wait_ms'] for r in rs),
                median_largest=med('largest'),first_ms=med('first_ms'),p95_first_ms=quant('first_ms',.95),
                median_raw=med('raw'),p10=quant('qualified',.1),seconds=sec,whole=total('visible')/sec,
                native_s=total('native')/sec,byte_s=total('bytes')/sec,accepted_min=60*total('accepted')/sec)


def score(d,ref):
    tok,rows=records(d,ref)
    reviews=grades()
    seen=[examine(tok,r,t,reviews) for r,t in rows]
    assert set(reviews)=={r['key'] for r in seen}
    groups={m:stats([v for v in seen if v['m']==m]) for m in ARMS}
    pairs=[]
    for i in range(len(requests())):
        serial,batch=[next((r,t) for r,t in rows if r['i']==i and r['m']==m) for m in ('serial','batch')]
        s,a=serial
        b,z=batch
        assert s['digest']==b['digest'] and s['sizes']==b['sizes'] and s['common']==b['common']
        match=[x==y for x,y in zip(a['ids'],z['ids'],strict=True)]
        pairs.append(dict(i=i,same=s['hex']==b['hex'],tokens=match,
                          serial=s['end_ns']/1e9,batch=b['end_ns']/1e9))
    p=groups['batch']
    gates=dict(wider=p['accepted']==len(pairs) and p['p10']>=100 and p['p95_first_ms']<=2000,
               completion=p['accepted']>=5 and p['seconds']<=.75*groups['serial']['seconds']
               and p['accepted_min']>max(groups[m]['accepted_min'] for m in ('direct','serial')))
    return dict(gates=gates,groups=groups,comparison=pairs,calibration=calibration(d,tok),rows=seen)


if __name__=='__main__':
    print(json.dumps(score(*map(Path,sys.argv[1:])),separators=(',',':'),ensure_ascii=False))
