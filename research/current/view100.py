"""Render an offline result explorer. All output text goes through textContent."""
from pathlib import Path
import json
import sys

root=Path(__file__).parent
results,flip,html=map(Path,sys.argv[1:])
data=json.loads(results.read_text())
data['flip']=json.loads(flip.read_text())['rows']
for r in data['rows']:
    for k in ('key','steps','digest','read_ns','kib','right','top','ns','group'):
        r.pop(k,None)
    if r['arm']!='judge':
        r.pop('scores',None)
        r.pop('options',None)
payload=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
html.write_text((root/'template.html').read_text().replace('__DATA__',payload))
