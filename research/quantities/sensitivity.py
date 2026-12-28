"""Post hoc tolerance for a correct number in a completed two-input equation."""
import json
import re
import sys
from pathlib import Path
from cases import cases,normal

EXPR=re.compile(r'\s*([0-9,]+)\s*([-+−])\s*([0-9,]+)\s*=\s*([0-9,]+)\s*[.]?\s*')


def credit(t,r):
    if not t['values'] or r.get('call',{}).get('stop')!='eog':
        return False
    x=EXPR.fullmatch(r['answer'])
    if not x or not all(normal(x[k]).isdigit() for k in [1,3,4]):
        return False
    a,b,y=[int(normal(x[k])) for k in (1,3,4)]
    plus=x[2]=='+'
    return (sorted([a,b])==sorted(t['values']) and plus==(t['operation']=='sum')
            and y==(a+b if plus else a-b) and str(y)==t['answers'][0])


def recount(data):
    docs=cases()
    out={}
    for m in data['groups']:
        rows=[r for r in data['rows'] if r['m']==m]
        extra=[dict(i=r['i'],j=r['j'],answer=r['answer']) for r in rows
               if not r['pass'] and credit(docs[r['i']]['turns'][r['j']],r)]
        out[m]=dict(original=sum(r['pass'] for r in rows),extra=extra,relaxed=sum(r['pass'] for r in rows)+len(extra))
    return out


if __name__=='__main__':
    print(json.dumps(recount(json.loads(Path(sys.argv[1]).read_text())),indent=2,ensure_ascii=False))
