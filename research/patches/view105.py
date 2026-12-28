"""Compact event stream and lexical overlap information for a standalone comparison."""
from score105 import *
from score98 import ends
d,tokenfile,output=map(Path,sys.argv[1:])
assert sha(tokenfile)==REF
tok=Tokenizer.from_file(str(tokenfile))
info=json.loads((ROOT/'results.json').read_text())
cs=requests()
for r,z in zip(info['rows'],records(d),strict=True):
    assert r['i']==z['i'] and r['m']==z['m']
    c=cs[r['i']]
    raw=bytes.fromhex(z['hex'])
    assert r['text'].encode()==raw
    source=[words(' '.join(c['draft'])),words(c['update']),words(c['brief'])]
    flags=overlap(words(r['text']),source,4)
    r['flags']=[list(m.span()) for m,match in zip(re.finditer(r"[^\W_]+",r['text']),flags,strict=True) if match]
    assert all(ord(x)<65536 for x in r['text'])
    r['events']=[]
    for n,ns in z['events']:
        r['events'].append([len(raw[:n].decode(errors='ignore')),ns/1e6])
data=dict(items=items(),**info)
encoded=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
output.write_text((ROOT/'template.html').read_text().replace('__DATA__',encoded))
