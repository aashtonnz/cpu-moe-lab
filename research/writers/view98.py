"""Embed the scored prose and measurements as inert data in an offline page."""
from launch98 import ROOT,Path,tasks
import sys
import json

data=json.loads(Path(sys.argv[1]).read_text())
data['tasks']=tasks()
for r in data['rows']:
    for k,v in list(r.items()):
        if isinstance(v,float):
            r[k]=round(v,3)
payload=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
Path(sys.argv[2]).write_text((ROOT/'template.html').read_text().replace('__DATA__',payload))
