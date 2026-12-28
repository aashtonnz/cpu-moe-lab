"""Build a self-contained view with no remote scripts or data."""
import json
from pathlib import Path
import sys
from handoff_score import load,summary,ARMS
from stress_run import probe

HERE=Path(__file__).resolve().parent


def create(src,folder,target):
    rows=load(src,folder)
    data=summary(rows)
    data['traps']=probe(folder)
    data['examples']=[dict(pair=r['pair'],text=r['text'],answers=r['answers'],proposal=r['proposal'],
         values={a:[m['text'],m['ok'],m['hit'],m['stop']] for a,m in r['methods'].items()})
         for r in rows if r['group'] in ('calendar','python')]
    template=(HERE/'template.html').read_text()
    target.write_text(template.replace('__DATA__',json.dumps(data,separators=(',',':')).replace('<','\\u003c')))


if __name__=='__main__':
    create(*map(Path,sys.argv[1:]))
