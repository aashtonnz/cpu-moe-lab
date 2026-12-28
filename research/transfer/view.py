import json
from pathlib import Path
import sys

HERE=Path(__file__).parent
source=json.loads((HERE/'results.json').read_text())
# Store only the data displayed by the offline viewer.
for case in source['records']:
    for result in case['answers'].values():
        for k in ('prep','big_ms','gap','visible'):
            result.pop(k,None)
blob=json.dumps(source,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
Path(sys.argv[1]).write_text((HERE/'template.html').read_text().replace('__DATA__',blob))
