"""Build a completely offline comparison from the archived evidence."""
from pathlib import Path
import json,re,sys
root=Path(__file__).resolve().parent
def create(d,output):
    def read(name):
        return json.loads((d/(name+'.json')).read_text())
    s=read('results')
    for r in s['rows']:
        tokens=list(re.finditer(r'[^\W_]+',r['text']))
        assert len(tokens)==r['lexical']
    s['probe']=read('probe')
    s['cycles']=read('cycles')['groups']
    s['cases']=json.loads((root/'tasks.json').read_text())
    raw=json.dumps(s,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    output.write_text((root/'template.html').read_text().replace('__DATA__',raw))


if __name__=='__main__':
    create(*map(Path,sys.argv[1:]))
