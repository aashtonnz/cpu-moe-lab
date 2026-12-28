"""Supplementary comparison. Repeat the reader checks with and without retained sentence evidence."""
import json
import sys
import random
from pathlib import Path
from engine102 import Session,Extractor,sha
from data102 import sessions


class ChecksOnly(Session):
    def generate(self,doc,q):
        return '',None


def measure(base,d):
    reader=Extractor(base)
    ts=sessions()
    ChecksOnly(reader,None).reply('select','A lamp costs 20 euros. A pen costs 1 euro.','How much is the lamp?')
    rng=random.Random(10202)
    order=list(range(len(ts)))
    rng.shuffle(order)
    with (d/'memory.jsonl').open('x') as f:
        for cycle in range(2):
            for place,i in enumerate(order):
                for mode in ('fresh','reuse')[::(-1 if (cycle+place)%2 else 1)]:
                    s=ChecksOnly(reader,None)
                    for j,t in enumerate(ts[i]['turns']):
                        if mode=='fresh':
                            s.cache.clear()
                        r=s.reply('select',t['doc'],t['question'])
                        print(json.dumps(dict(i=i,j=j,mode=mode,cycle=cycle,ns=r['check_ns'],hits=r['hits'],
                              answer=r['whole']['answer'],reason=r['reason'],
                              pieces=[p['answer'] for p in r['local']])),file=f)


def report(d):
    main={(r['i'],r['j']):r for r in map(json.loads,(d/'trace.jsonl').read_text().splitlines()) if r['m']=='select'}
    rows=list(map(json.loads,(d/'memory.jsonl').read_text().splitlines()))
    assert len(rows)==160 and len(main)==40
    out=dict(trace=sha(d/'memory.jsonl'))
    for mode in ('fresh','reuse'):
        group=[r for r in rows if r['mode']==mode]
        assert {(r['cycle'],r['i'],r['j']) for r in group}=={(c,i,j) for c in (0,1) for i,j in main}
        decisions=changes=0
        for r in group:
            m=main[r['i'],r['j']]
            assert r['hits']==(m['hits'] if mode=='reuse' else [False]*len(m['hits']))
            assert r['ns']>0
            changes+=r['pieces']!=[p['answer'] for p in m['local']]
            decisions+=r['answer']!=m['whole']['answer'] or r['reason']!=m['reason']
        def elapsed(selected):
            return round(sum(r['ns'] for r in selected)/2e9,6)
        out[mode]=dict(seconds_per_pass=elapsed(group),edits_s=elapsed([r for r in group if r['j']>=3]),
                       changed_decisions=decisions,changed_evidence=changes,
                       seconds_by_pass=[round(2*elapsed([r for r in group if r['cycle']==c]),6) for c in (0,1)])
    return out


if __name__=='__main__':
    args=list(map(Path,sys.argv[1:]))
    if len(args)==2:
        measure(*args)
    print(json.dumps(report(args[-1]),indent=2))
