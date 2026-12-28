from cases import ROOT,cases,json,sys,Path
results,extra,out=map(Path,sys.argv[1:])
data=json.loads(results.read_text())
broad=json.loads(extra.read_text())['groups']['all']
for r in data['rows']:
    r['cap']=r.pop('call',{}).get('stop')=='length'
payload=dict(docs=cases(),groups=data['groups'],rows=data['rows'],broad=broad)
encoded=json.dumps(payload,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
out.write_text((ROOT/'template.html').read_text().replace('__DATA__',encoded))
