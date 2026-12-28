"""Build the offline report using only Python's standard library."""
import json,sys
from pathlib import Path
root=Path(__file__).resolve().parent
def read(f):
    return json.loads((root/(f+'.json')).read_text())
data=read('results')
import ast
for s in ast.parse((root/'live108.py').read_text()).body:
    if isinstance(s,ast.Assign) and isinstance(s.targets[0],ast.Name) and s.targets[0].id in ('BRIEF','DECIDE'):
        data[s.targets[0].id.lower()]=ast.literal_eval(s.value).strip()
data.update(tasks=read('tasks'),diagnostic=read('diagnostic'),
            energy={p:row['means'] for p,row in read('energy').items()})
encoded=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
Path(sys.argv[1]).write_text((root/'template.html').read_text().replace('__DATA__',encoded))
