"""Build the offline, inspectable comparison."""
from pathlib import Path
import json
import sys
from analyse import load,summary

rows=load(Path(sys.argv[1]))
for_view=[{**r,'arms':{k:{f:v[f] for f in ('ms','first','kept','text','ok','stale','stop')} for k,v in r['arms'].items()}} for r in rows]
value=json.dumps(dict(records=for_view,**summary(rows)),separators=(',',':')).replace('<','\\u003c')
Path(sys.argv[2]).write_text(Path(__file__).with_name('template.html').read_text().replace('__DATA__',value))
