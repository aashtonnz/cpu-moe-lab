"""Build the network-free architecture comparison from graded records."""
import json
from pathlib import Path
import sys
from analyze import ARMS,GROUPS

HERE=Path(__file__).resolve().parent


def extract(root):
    raw=json.loads((root/'decisions.json').read_text())
    speeds={name:[x['avg_ts'] for x in json.loads((root/(name+'.json')).read_text())]
            for name in ('LFM2-700M','LFM2.5-1.2B-Instruct')}
    rows=[dict(group=r['group'],tool=r['tool'],
               result={k:[int(v['correct']),round(v['ms'],7),v['stop']] for k,v in r['methods'].items()})
          for r in raw]
    return dict(groups=GROUPS,arms=ARMS,speeds=speeds,rows=rows)


def page(root):
    template=(HERE/'template.html').read_text()
    assert template.count('/*INSERT*/')==1
    return template.replace('/*INSERT*/',json.dumps(extract(root),separators=(',',':')))


if __name__=='__main__':
    Path(sys.argv[2]).write_text(page(Path(sys.argv[1])))
