"""Exploratory sensitivity to three completed responses and one ambiguous document."""
from pathlib import Path
import sys
import json

EXTRA = {
    (1,1): '13 years',
    (5,1): '54 - 23 = 31',
    (3,4): 'The passage does not specify who led the Toungoo dynasty. Therefore, the answer is UNKNOWN.',
}


def recount(data):
    out={}
    for relax in (False,True):
        for drop in (False,True):
            rows=[r for r in data['rows'] if not drop or r['i']!=4]
            def accepted(r):
                if r['pass'] or not relax:
                    return r['pass']
                return (r.get('call',{}).get('stop')=='eog'
                        and r['answer']==EXTRA.get((r['i'],r['j'])))
            counts={m:sum(accepted(r) for r in rows if r['m']==m) for m in ['fast','qwen','select']}
            possible={(r['i'],r['j']) for r in rows if r['m']!='select' and accepted(r)}
            key=('extra' if relax else 'locked')+('_without_union' if drop else '')
            out[key]=dict(n=len(rows)//3,**counts,oracle=len(possible))
    return out


if __name__=='__main__':
    print(json.dumps(recount(json.loads(Path(sys.argv[1]).read_text())),indent=2))
