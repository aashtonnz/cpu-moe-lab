"""Common visible-token rates and separate overlap, quality and format measures."""
from audit105 import *
from score98 import stream
from collections import Counter
import math,statistics

GROUPS={'all':range(8),'local':range(4),'decision':range(4,6),'fresh':range(6,8)}


def words(s):
    return [w.casefold() for w in re.findall(r"[^\W_]+",s)]


def overlap(output,sources,k):
    grams={tuple(src[i:i+k]) for src in sources for i in range(len(src)-k+1)}
    flags=[False]*len(output)
    for i in range(len(output)-k+1):
        if tuple(output[i:i+k]) in grams:
            flags[i:i+k]=[True]*k
    return flags


def ordered(w,seqs):
    start=0
    for seq in seqs:
        pos=next((i for i in range(start,len(w)-len(seq)+1) if w[i:i+len(seq)]==seq),None)
        if pos is None:
            return False
        start=pos+len(seq)
    return True


def gradefile():
    out={}
    with (ROOT/'review.tsv').open() as f:
        for k,a,b,why in csv.reader(f,delimiter='\t'):
            assert k not in out and a in '01' and b in '01' and why.strip()
            out[k]=dict(facts=a=='1',prose=b=='1',why=why)
    return out


def assess(r,c,t,ref,grades):
    i=r['i']
    text=bytes.fromhex(r['hex']).decode(errors='replace')
    k=key(i,text)
    review=grades[k]
    common=stream(dict(r,events=[[0,n,ns] for n,ns in r['events']]),ref)
    common['native']=len(r.get('native',[]))
    w=words(text)
    draft=words(' '.join(c['draft']))
    source=[draft,words(c['update']),words(c['brief'])]
    counts={str(n):sum(overlap(w,source,n)) for n in (2,4,8)}
    unmatched=len(w)-counts['4']
    excess=sum((Counter(w)-sum((Counter(seq) for seq in source),Counter())).values())
    outside=len(set(w)-set(sum(source,[])))
    required=[words(c['draft'][p-1]) for p in t['required'][i%2]]
    preserve=ordered(w,required)
    copied_sentences=sum(ordered(w,[words(s)]) for s in c['draft'])
    original=t['kind']!='Synthesis' or (not any(overlap(w,[draft],7)) and not copied_sentences)
    clean=text.strip()
    format_ok=bool(clean) and not re.search(r'\n\s*\n|^\s*(?:[-*#]|[0-9]+[.)|])\s*',clean,re.M)
    length=95<=common['words']<=160 and common['visible']>=128
    finished=r['stop'] in ('eog','copy') and not r['error']
    good=review['facts'] and review['prose'] and original and preserve and format_ok and finished
    accepted=good and length
    smooth=accepted and common['smooth']
    direct_tokens=len(ref.encode(text,add_special_tokens=False).ids)
    assert direct_tokens==common['visible']
    return dict(i=i,m=r['m'],key=k,text=text,**review,**common,clean=format_ok,original=original,
                preserved=preserve,length=length,finished=finished,useful=good,accepted=accepted,
                qualified=common['raw'] if smooth else 0.,error=r['error'],kept=r['kept'],ops=r['ops'],
                copied_sentences=copied_sentences,lexical=len(w),overlap=counts,outside_runs=unmatched,
                excess=excess,absent_types=outside,first_native_ms=r['native'][0][2]/1e6 if r.get('native') else None,
                prompt=r.get('prompt',0),script=bytes.fromhex(r.get('model_hex','')).decode(errors='replace')
                if r['m'].endswith('_patch') else None)


def stats(rs):
    n=len(rs)
    def total(k):
        return sum(r[k] for r in rs)
    def quant(k,p):
        return sorted(r[k] for r in rs)[math.ceil(n*p)-1]
    def med(k):
        return statistics.median(r[k] for r in rs)
    def rate(x):
        return x*1000/total('end_ms')
    return dict(n=n,facts=total('facts'),prose=total('prose'),length=total('length'),valid=total('finished'),
                useful=total('useful'),accepted=total('accepted'),smooth=total('smooth'),
                pairs=sum(all(x['accepted'] for x in rs if x['i']//2==i) for i in {r['i']//2 for r in rs}),
                seconds=total('end_ms')/1000,p50_s=med('end_ms')/1000,first_s=med('first_ms')/1000,
                p95_first_s=quant('first_ms',.95)/1000,p10_qualified=quant('qualified',.1),median_raw=med('raw'),
                fast=sum(r['qualified']>=100 for r in rs),whole=rate(total('visible')),
                native=total('native'),visible=total('visible'),prompt=total('prompt'),lexical=total('lexical'),
                accepted_per_minute=60*rate(total('accepted')),retained=sum(len(r['kept']) for r in rs),
                exact_sentences=total('copied_sentences'),outside_runs=total('outside_runs'),excess=total('excess'),
                outside_rate=rate(total('outside_runs')),
                accepted_outside_rate=rate(sum(r['outside_runs'] for r in rs if r['accepted'])),
                overlap={k:sum(r['overlap'][k] for r in rs) for k in ('2','4','8')},
                big=sum(r['largest']>8 for r in rs),stalls=sum(r['gap_ms']>250 for r in rs),
                eligible_100=sum(r['raw']>=100 and r['accepted'] for r in rs))


def score(d,refpath):
    assert sha(refpath)==REF
    ref=Tokenizer.from_file(str(refpath))
    gs=gradefile()
    ts=items()
    cs=requests()
    rs=[assess(r,cs[r['i']],ts[r['i']//2],ref,gs) for r in records(d)]
    assert set(gs)=={r['key'] for r in rs}
    groups={m:{k:stats([r for r in rs if r['m']==m and r['i'] in ids])
               for k,ids in GROUPS.items()} for m in ARMS}
    gates={}
    for name in ('l','q'):
        p=groups[name+'_patch']
        a,l,b=p['all'],p['local'],groups[name+'_direct']['local']
        gates[name]=dict(wider=a['accepted']==8 and a['p10_qualified']>=100 and a['p95_first_s']<=2,
                         fresh=p['fresh']['pairs']==1,local=l['accepted']==4 and
                         l['accepted']>groups['copy']['local']['accepted'] and l['seconds']<=.75*b['seconds']
                         and l['accepted_per_minute']>b['accepted_per_minute'])
    return dict(groups=groups,gates=gates,rows=rs)


if __name__=='__main__':
    print(json.dumps(score(*map(Path,sys.argv[1:])),ensure_ascii=False,separators=(',',':')))
