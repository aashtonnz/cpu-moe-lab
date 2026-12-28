"""Recount outcomes from raw tokens and make descriptive paired intervals."""
from collections import Counter,defaultdict
from decimal import Decimal
import json
from pathlib import Path
import random
import re
import sys

from compare import body,build,digest
from analyze import PAIRS


def check(root,source):
    rows=json.loads((root/'decisions.json').read_text())
    support,tests=build(source)
    meta=json.loads((root/'quality/meta.json').read_text())
    raw={}
    for key in ('lfm25','lfm07'):
        tsv=(root/'quality'/(key+'.tsv')).read_text().splitlines()
        for line in tsv[1:]:
            tag,n,stop,ms,rss,answer,ids,times=line.split('\t')
            assert (tag,key) not in raw
            raw[tag,key]=bytes.fromhex(answer).decode(errors='replace').strip(),stop,float(ms)
    assert len(raw)==384
    detail={}
    for i,(row,case) in enumerate(zip(rows,tests,strict=True)):
        assert (row['group'],row['key'])==(case['group'],case['key'])
        op=meta['records'][i]
        for k,v in row['methods'].items():
            if row['tool'] and k in ('local','combined','tools'):
                text=op['tool']
                assert v['stop']=='tool'
            elif k in ('local','memory'):
                text=op['transfer']
            else:
                branch={'tools':'direct','small':'direct','combined':'near'}.get(k,k)
                model='lfm07' if k=='small' else 'lfm25'
                text,reason,cost=raw[digest(f'{i}/{branch}')[:16],model]
                assert v['stop']==reason and v['ms']>=cost
            assert (v['text'] or '').strip()==(text or '')
            valid=bool(text) and v['stop'] not in ('length','timeout')
            if case['group']=='math' and valid:
                cleaned=text.replace(',','')
                good=bool(re.fullmatch(r'[+-]?\d+(?:\.\d+)?',cleaned)) and Decimal(cleaned)==Decimal(case['answers'][0].replace(',',''))
            else:
                good=text in case['answers']
            assert (valid and good)==v['correct'],(case['key'],k)
    for a,b in PAIRS:
        clusters=defaultdict(lambda:defaultdict(int))
        changes=Counter()
        for i,r in enumerate(rows):
            v=int(r['methods'][a]['correct'])-int(r['methods'][b]['correct'])
            clusters[r['group']][r['pair'] if r['pair'] is not None else i]+=v
            changes[r['group']]+=v
        rng=random.Random(870)
        values=[list(group.values()) for group in clusters.values()]
        assert sorted(map(len,values))==[12,24,24,24]
        sim=sorted(sum(sum(rng.choices(g,k=len(g))) for g in values) for _ in range(10000))
        detail[a+'-'+b]=dict(delta=dict(changes),low=sim[249],high=sim[9749])
    # Exploratory check suggested by repeated answers in the reading logs.
    overlaps={}
    for arm,field in (('near','hit'),('random','control')):
        matches=[]
        for record,case,stored in zip(rows,tests,meta['records'],strict=True):
            if case['group']!='reading':
                continue
            reply=(record['methods'][arm]['text'] or '').strip().lower()
            previous=support[stored[field]]
            if (len(reply)>=4 and reply!='unknown' and reply in body(previous['turns']).lower()
                    and reply not in body(case['turns']).lower()):
                assert not record['methods'][arm]['correct']
                matches.append(dict(current=case['key'],example=previous['key']))
        overlaps[arm]=matches
    return dict(intervals=detail,reading_overlap=overlaps)


if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[2]),Path(sys.argv[1])),indent=2))
