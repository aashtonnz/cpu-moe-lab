"""Offline comparison with source highlights. Render model output as text only."""
from pathlib import Path
import json
import sys

root=Path(__file__).parent
results,html=map(Path,sys.argv[1:])
data=json.loads(results.read_text())
for r in data['rows']:
    for k in ('read_ns','ns','positions','id','prompt','tokens'):
        r.pop(k,None)
    for p in r.get('picks',[]):
        p.pop('margin',None)
payload=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
html.write_text((root/'template.html').read_text().replace('__DATA__',payload))
