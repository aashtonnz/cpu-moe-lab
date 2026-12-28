"""Export the recorded comparisons for offline inspection."""
import argparse
import json
from pathlib import Path


def export(folder,target):
    studies=[]
    for key in ('raw','second'):
        root=folder/key
        scores=json.loads((root/'summary.json').read_text())
        data={}
        items={}
        for name in scores:
            data[name]={}
            for r in json.loads((root/(name+'.json')).read_text()):
                g=str(r['group'])
                v=r['variant']
                items.setdefault(g,{})[v]={k:r[k] for k in ('rules','question','expected')}
                result=r['result']
                neighbors=[n for c in result.get('parsed',[]) for n in c.get('neighbors',[])]
                data[name].setdefault(g,{})[v]=dict(answer=result['answer'],verified=r['verified'],
                       note=result.get('reason',''),matches=neighbors,us=r['us'])
        studies.append(dict(scores=scores,data=data,items=items))
    template=Path(__file__).with_name('explore.html').read_text()
    payload=json.dumps(studies,separators=(',',':')).replace('<',r'\u003c')
    target.write_text(template.replace('__DATA__',payload))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('target',type=Path)
    a=p.parse_args()
    export(a.folder,a.target)
