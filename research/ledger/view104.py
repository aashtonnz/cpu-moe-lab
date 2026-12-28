"""Offline comparison with the actual recorded replies and indexed row details."""
from cases104 import *
from index104 import Memory

src,dst=map(Path,sys.argv[1:])
s=json.loads(src.read_text())
ts=cases()
for item in ts:
    for t in item['turns']:
        m=Memory()
        m.refresh(t['doc'])
        t['rows']=[[r[k] for k in ['value','start','end','terms']] for r in m.rows]
for r in s['rows']:
    r['cap']=r.get('call',{}).get('stop')=='length'
    for key in ['prob','call','copy','backend_ns','ns','pipe_ns','index_ns','query_ns','sources']:
        r.pop(key,None)
encoded=json.dumps(dict(items=ts,groups=s['groups'],rows=s['rows']),ensure_ascii=False,separators=(',',':'))
dst.write_text((ROOT/'template.html').read_text().replace('__DATA__',encoded.replace('<',r'\u003c')))
