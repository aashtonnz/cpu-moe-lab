"""Recompute option-order sensitivity from both sets of digit scores."""
from read100 import Path,sys,json,cases,parse,spans,choice,decide,sha
from score100 import digest,trace


def compare(d):
    tasks=cases()
    base={(r['i'],r['arm']):r for r in trace(d) if r['arm'] in ('Q','L')}
    rows=[]
    for line in (d/'flip.jsonl').read_text().splitlines():
        r=json.loads(line)
        i,m=r['i'],r['arm']
        t=tasks[i]
        op=spans(parse(t['request'])[0],t['source'])
        opts=[op[0],*reversed(op[1:])]
        assert r['digest']==digest(m,choice(t['request'],t['source'],opts))
        old=base.pop((i,m))
        assert old['options']==op and len(r['scores'])==2 and all(len(s)==len(opts) for s in r['scores'])
        before=old['values']
        after=[opts[p]['value'] for p in decide(r['scores'])]
        rows.append(dict(i=i,arm=m,changed=before!=after,original=before,reversed=after,
                         original_ok=before==t['key'],reversed_ok=after==t['key']))
    assert not base
    groups={}
    for m in ('L','Q'):
        sub=[r for r in rows if r['arm']==m]
        groups[m]=dict(n=len(sub),changed=sum(r['changed'] for r in sub),
                      original=sum(r['original_ok'] for r in sub),reversed=sum(r['reversed_ok'] for r in sub),
                      stable_correct=sum(r['original_ok'] and r['reversed_ok'] for r in sub))
    return dict(groups=groups,trace=sha(d/'flip.jsonl'),rows=rows)


if __name__=='__main__':
    print(json.dumps(compare(Path(sys.argv[1])),separators=(',',':')))
