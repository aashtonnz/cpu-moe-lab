"""Render text and model outputs only via textContent."""
import json
from pathlib import Path
import re
import sys
from data102 import sessions

src,dst=map(Path,sys.argv[1:])
data=json.loads(src.read_text())
docs=sessions()
for r in data['rows']:
    if 'call' in r:
        r['call']={'kept':r['call']['kept']}
    if 'local' in r:
        t=docs[r['i']]['turns'][r['j']]
        r['sentences']=re.split(r'(?<=[.!?])\s+',t['doc'].strip())
        r['local']=[dict(answer=p['answer']) for p in r['local']]
payload=dict(docs=docs,groups=data['groups'],rows=data['rows'])
encoded=json.dumps(payload,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
dst.write_text(Path(__file__).with_name('template.html').read_text().replace('__DATA__',encoded))
