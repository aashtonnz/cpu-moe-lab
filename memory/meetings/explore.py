"""Build a standalone browser for the recorded trials. No inference or network."""
import json
import sys
from pathlib import Path


def export(root,target):
    sets=[]
    for folder,label in [('raw','First test'),('second','Fresh test')]:
        d=root/folder
        summary=json.loads((d/'summary.json').read_text())
        runs={}
        for name in summary:
            rows=json.loads((d/(name+'.json')).read_text())
            runs[name]=[dict(answer=r['result']['answer'],reason=r['result'].get('reason'),
                             verified=r['verified'],wrong=r['wrong'],us=r['us']) for r in rows]
        items=[{k:r[k] for k in ('rules','question','pair','control','expected','events','query')} for r in rows]
        sets.append(dict(label=label,summary=summary,runs=runs,items=items))
    template=Path(__file__).with_name('explore.html').read_text()
    target.write_text(template.replace('__DATA__',json.dumps(sets,separators=(',',':')).replace('<',r'\u003c')))


if __name__=='__main__':
    export(Path(sys.argv[1]),Path(sys.argv[2]))
