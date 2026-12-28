"""Build an offline interactive report from the natural reading examples."""
import argparse
import json
from pathlib import Path
from report import MODES, N, records


def build(folder,dest):
    rows,_,decisions=records(folder)
    items=[dict(topic=r['topic'].replace('_',' '),q=r['q'],text=r['text'],short=r['short'],
                refs=list(dict.fromkeys(r['refs'])),runs={}) for r in rows[:N]]
    for d in decisions:
        if d['i']<N:
            items[d['i']]['runs'][d['mode']]={k:d[k] for k in ('answer','route','cpu_ms','wall_ms','exact','f1','complete')}
    assert all(tuple(item['runs'])==MODES for item in items)
    data=json.dumps(items,ensure_ascii=True).replace('<','\\u003c')
    dest.write_text(Path(__file__).with_name('explorer.html').read_text().replace('__DATA__',data),encoding='utf8')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    build(args.folder,args.output)
