"""A second tally from opaque raw IDs and a diagnostic for final numbers with units."""
from hashlib import sha256
from collections import Counter
import json
from pathlib import Path
import re
import sys

from run89 import decide,make
from grade89 import final,right


def audit(src,folder,scores):
    rows=make(src)
    meta=json.loads((folder/'meta.json').read_text())
    helper=meta['helpers']
    checks={}
    for model,style in meta['order']:
        arm=model+'-'+style
        raw={}
        for line in (folder/(arm+'.tsv')).read_text().splitlines():
            key,_,stop,ms,_,value,ids,ts=line.split('\t')
            assert key not in raw
            raw[key]=(stop,float(ms),bytes.fromhex(value).decode(errors='replace').strip(),[float(v) for v in ts.split(',') if v])
        assert len(raw)==57
        counts=Counter()
        successful=set()
        seconds=sum(x['ms'] for x in helper)/1000
        prefill=0
        tails=0
        numeric=[]
        for i,row in enumerate(rows):
            a=helper[i]
            if a['value'] is None:
                tag=sha256(f'{model}/{style}/{i}'.encode()).hexdigest()[:16]
                stop,ms,text,ts=raw[tag]
                seconds+=ms/1000
                prefill+=(ts[0] if ts else ms)/1000
                tails+=(ms-ts[0] if ts else 0)/1000
                normal=stop=='eog'
                if row['group']=='math' and normal and not right(row,text):
                    # Deliberately permissive. The last number may be unrelated to the conclusion.
                    nums=re.findall(r'(?<![\d.])[-+]?\d[\d,]*(?:\.\d+)?',text)
                    if nums and right(row,nums[-1].rstrip(',')):
                        numeric.append(i)
            else:
                text=a['value']
                normal=a['op']==row['op'] and row['op'] is not None
            if normal and right(row,text):
                successful.add(i)
                counts[row['pair']]+=1
        pairs=sum(c==2 for c in counts.values())
        got=scores['groups']['all'][arm]
        assert (pairs,len(successful))==(got['pairs'],got['ok'])
        assert abs(seconds-got['seconds'])<0.00001
        relaxed=successful.union(numeric)
        checks[arm]=dict(verified_correct=len(successful),verified_pairs=pairs,
            verified_seconds=round(seconds,5),through_first_seconds=round(prefill,5),
            after_first_seconds=round(tails,5),extra_last_numbers=numeric,
            relaxed_math_pairs=sum(i in relaxed and i+1 in relaxed for i in range(32,48,2)))
    return checks


if __name__=='__main__':
    print(json.dumps(audit(Path(sys.argv[1]),Path(sys.argv[2]),json.loads(Path(sys.argv[3]).read_text())),indent=2))
