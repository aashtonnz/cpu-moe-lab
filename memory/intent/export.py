"""Build a standalone comparison of all recorded predictions."""
from argparse import ArgumentParser
import json
from pathlib import Path


def export(folder,output):
    studies=[]
    for dirs in [('raw',),('replication','source','delivery')]:
        scores={};predictions={};cases={}
        for key in dirs:
            path=folder/key
            for m,summary in json.loads((path/'summary.json').read_text()).items():
                name=(key+'_' if key in ('source','delivery') else '')+m
                scores[name]=summary
                predictions[name]={}
                for row in json.loads((path/(m+'.json')).read_text()):
                    g=row['group']
                    slot=row['intent']+'_'+(row['action'] or 'none')
                    item=cases.setdefault(g,dict(title=row['title'],original=row['original'],
                                                 target=row['target'],items={}))
                    item['items'][slot]=dict(text=row['text'],intent=row['intent'],action=row['action'])
                    result=row['result']
                    detail={k:result[k] for k in ['intent','action','state','reason','commitment','evidence'] if k in result}
                    detail.update(verified=row['verified'],false_change=row['false_change'])
                    predictions[name].setdefault(g,{})[slot]=detail
        studies.append(dict(cases=cases,scores=scores,answers=predictions))
    content=json.dumps(studies,separators=(',',':')).replace('<',r'\u003c')
    output.write_text(Path(__file__).with_name('viewer.html').read_text().replace('__DATA__',content))


if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    export(a.folder,a.output)
