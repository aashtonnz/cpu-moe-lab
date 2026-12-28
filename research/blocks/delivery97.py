"""Post-run sensitivity to the lab's burst and pause limits. No display simulation."""
import json
import sys
from score97 import records,MODELS,Tokenizer,Path,POLICY,sha


def intervals(row,tok,ref):
    ids=row['ids']
    text=row['text']
    offsets=ref.encode(text,add_special_tokens=False).offsets
    shown=0
    last=None
    gaps=[]
    bursts=[]
    for e in row['events']:
        s=tok.decode(ids[:e['stable']],skip_special_tokens=True).lstrip().rstrip('\ufffd')
        s=s[:len(text)]
        assert text.startswith(s)
        count=sum(b<=len(s) for a,b in offsets)
        if count==shown:
            continue
        assert count>shown
        bursts.append(count-shown)
        if last is not None:
            gaps.append(e['ms']-last)
        shown=count
        last=e['ms']
    assert shown==len(offsets)
    if last is not None:
        gaps.append(row['total']-last)
    return max(bursts,default=0),max(gaps,default=0)


def report(d,w,t):
    assert sha(t)=='aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4'
    ref=Tokenizer.from_file(str(t))
    tokens={m:Tokenizer.from_file(str(w/(m+'.json'))) for m in MODELS}
    result={}
    raw=list(records(d))
    for policy in POLICY:
        tok=tokens['serial' if policy=='serial' else 'block']
        observed=[intervals(r,tok,ref) for r in raw if r['method']==policy]
        result[policy]=dict(large_burst=sum(b>8 for b,g in observed),pause=sum(g>250 for b,g in observed),
                            either=sum(b>8 or g>250 for b,g in observed),largest=max(b for b,g in observed),
                            max_gap_ms=round(max(g for b,g in observed),2))
    return result


if __name__=='__main__':
    print(json.dumps(report(*map(Path,sys.argv[1:])),indent=2))
