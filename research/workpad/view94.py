"""Pack a local-only comparison with model text handled as plain text."""
import json
from pathlib import Path
import sys

HERE=Path(__file__).parent
main=json.loads((HERE/'results.json').read_text())
plain=json.loads((HERE/'plain.json').read_text())
for i,r in enumerate(main['records']):
    r['methods'].update({m.lower():v for m,v in plain['replies'][i].items()})
    for answer in r['methods'].values():
        for k in ('key','peak','model','setup','native','visible','prompt'):
            answer.pop(k)
main['groups']['all'].update({m.lower():v for m,v in plain['stats'].items()})
blob=json.dumps(main,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
Path(sys.argv[1]).write_text((HERE/'template.html').read_text().replace('__DATA__',blob))
