"""Store 36 agree/disagree flags per decision. No raw weights or hidden states."""
import json
from pathlib import Path
import sys
from measure import load,summary,ROOT


def pack(folder,tok):
    data=json.loads((ROOT/'results.json').read_text())
    full,cut,details=load(folder,tok)
    assert summary(full,cut,details)==data
    for item in data['details']:
        steps=full[item['i']][1:]
        item['tokens']=[['END' if x['stop'] else x['piece'].decode('utf8',errors='backslashreplace'),
                         sum(2**j for j,b in enumerate(x['hits']) if b)] for x in steps]
    return data


if __name__=='__main__':
    folder,tok,out=map(Path,sys.argv[1:])
    blob=json.dumps(pack(folder,tok),ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    out.write_text((ROOT/'template.html').read_text().replace('__DATA__',blob))
