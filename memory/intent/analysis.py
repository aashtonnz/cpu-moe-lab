"""Identify exact training overlap and recompute scores without affected contrasts."""
import json
from pathlib import Path
import sys
from examples import training
from trial import summarize
from read import parse


def overlaps(folder):
    texts=dict(training())
    out={}
    for study in ('raw','replication','source'):
        d=folder/study
        methods=json.loads((d/'summary.json').read_text())
        data=json.loads((d/(next(iter(methods))+'.json')).read_text())
        affected=[]
        for r in data:
            if r['intent']!='clarify':
                key=parse(r['text'],r['title'])['normalized']
                if key in texts:
                    affected.append([r['group'],r['intent'],r['action'],key,*texts[key]])
        pairs={(g,i) for g,i,*_ in affected}
        outcomes={}
        for m in methods:
            rows=json.loads((d/(m+'.json')).read_text())
            clean=[r for r in rows if r['intent']!='clarify' and (r['group'],r['intent']) not in pairs]
            outcomes[m]=dict(pairs=summarize(clean)['action_pairs'],
                             records=sum(r['verified'] for r in rows if r['intent']!='clarify' and
                              parse(r['text'],r['title'])['normalized'] not in texts))
        out[study]=dict(matches=affected,remaining_pairs=72-len(pairs),
                        remaining_records=144-len(affected),outcomes=outcomes)
    return out


if __name__=='__main__':
    print(json.dumps(overlaps(Path(sys.argv[1])),indent=2))
