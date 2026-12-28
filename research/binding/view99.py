"""Build a self-contained comparison with safe text-only model outputs."""
import json
from pathlib import Path
import sys

src=Path(__file__).parent
data=json.loads(Path(sys.argv[1]).read_text())
for row in data['rows']:
    row.pop('key')
    row.pop('group')
    row.pop('tokens')
    if row['m']!='learned':
        row.pop('details',None)
payload=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
Path(sys.argv[2]).write_text((src/'template.html').read_text().replace('__DATA__',payload))
