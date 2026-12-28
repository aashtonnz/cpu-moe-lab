import json
import sys
from pathlib import Path
from tokenizers import Tokenizer
from score import ROOT,load,report,METHODS


def prepare(folder,tokenizer):
    r=load(folder,tokenizer)
    tok=Tokenizer.from_file(str(tokenizer))
    data=report(r)
    assert data==json.loads((ROOT/'results.json').read_text())
    cases=[]
    for d in data['details']:
        i=d['i']
        learned=r[i,'L']
        pieces=[tok.decode([x],skip_special_tokens=False) for x in learned['ids']]
        assert ''.join(pieces)==learned['text']
        assert all(r[i,m]['match'] for m in METHODS)
        steps=[[b,[tok.decode([x],skip_special_tokens=False) for x in offer],h]
               for b,offer,h,t in learned['rounds'] if offer]
        cases.append(dict(task=d['task'],group=d['group'],stop=learned['stop'],pieces=pieces,
                          hits=learned['accepted'],steps=steps,ms=[r[i,m]['ms'] for m in METHODS]))
    return dict(groups=data['groups'],cases=cases)


if __name__=='__main__':
    folder,tok,out=map(Path,sys.argv[1:])
    data=json.dumps(prepare(folder,tok),separators=(',',':'),ensure_ascii=False).replace('<','\\u003c')
    out.write_text((ROOT/'template.html').read_text().replace('__DATA__',data))
