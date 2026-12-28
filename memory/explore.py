"""Create a local, offline what-if explorer from exact evaluator calls."""
from dataclasses import asdict
from itertools import combinations
from pathlib import Path
import json
import sys

from cases import CASES, question
from engine import Memory
from measure import examples


def build(root):
    results = json.loads((root/'results.json').read_text())
    demo = examples()
    scenarios = [('Parcel destinations', ' '.join(demo[0]['turns'][:-1]), demo[0]['events'],
                  [(q['day'],q['labels'],q['gold'],q['turns'][-1]) for q in demo])]
    for c in CASES:
        scenarios.append((c.name.capitalize(),c.plain,c.events,
                         [(d,t,a,question(d,t,'plain')) for d,t,a,_ in c.questions]))
    for title, text, events, questions in scenarios:
        labels = sorted({x for _,t,_,_ in questions for x in t} | {e[1] for e in events if e[1]!='*'})
        values = {}
        for day in ('today','tomorrow'):
            for n in range(1,len(labels)+1):
                for subset in combinations(labels,n):
                    # Include all history prefixes. Each trace is computed by the Python engine.
                    values[day+'/'+'/'.join(subset)] = [
                        asdict(Memory(events[:size]).decide(day,subset)) for size in range(len(events)+1)]
        snapshots = []
        for j, (day,tags,gold,q) in enumerate(questions):
            key = day+'/'+'/'.join(sorted(tags))
            if values[key][-1]['answer'] != gold:
                raise ValueError('Mismatch with case key')
            recorded = [r['response'] for r in results if r['method']=='lfm-plain'
                        and r['case']==title.lower() and r['variant']==j]
            snapshots.append(dict(key=key, question=q, expected=gold,
                                  reply=recorded[0] if recorded else None))
        yield dict(title=title, text=text, events=events, labels=labels, snapshots=snapshots,
                   values=values)


if __name__ == '__main__':
    data = json.dumps(list(build(Path(sys.argv[1]))), ensure_ascii=True).replace('<','\\u003c')
    Path(sys.argv[2]).write_text(Path(__file__).with_name('explorer.html').read_text().replace('__DATA__', data))
