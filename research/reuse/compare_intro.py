"""Verify identical prompts, first-block retention and emitted responses."""
import hashlib
import json
from pathlib import Path
from statistics import median
import sys

from analyse import load,check_answer
from intro import fixture
from study import HERE,WEIGHTS,jobs,sha


def compare(folder):
    meta=json.loads((folder/'intro.json').read_text())
    assert meta['script']==sha(HERE/'intro.py') and meta['weights']==WEIGHTS
    assert hashlib.sha256(fixture()).hexdigest()==meta['inputs']
    main=load(folder)
    tokens=json.loads((folder/'tokens.json').read_text())
    assert all(row[:32]==tokens[0][:32] for row in tokens)
    by_text={r['text']:r for r in main}
    lines=(folder/'intro.tsv').read_text().splitlines()
    durations=[]
    identical=correct=retained=stale=0
    for line,job in zip(lines,(x for x in jobs() if x[1]=='reuse' or x[-1] is None),strict=True):
        key,mode,reset,prompt,row=job
        tag,m,n,common,keep,stop,ms,peak,raw,ids,ts=line.split('\t')
        assert tag==key and m==mode
        if row is None:
            continue
        primary=by_text[row['text']]
        assert int(n)==primary['prompt'] and int(common)==primary['common']
        assert int(keep)==(0 if reset else 32) and float(ms)>0
        values=[int(x) for x in ids.split(',') if x]
        times=[float(x) for x in ts.split(',') if x]
        assert len(values)==len(times)<=24 and times==sorted(times)
        assert all(0<=t<=float(ms) for t in times)
        assert stop in ('eog','length') and (stop=='length')==(len(values)==24)
        text=bytes.fromhex(raw).decode()
        ref=primary['arms']['reuse']
        identical+=values==ref['ids'] and text==ref['text'] and stop==ref['stop']
        score=check_answer(row,text,stop)
        correct+=score['ok']
        stale+=score['stale']
        retained+=int(keep)
        durations.append(float(ms))
    assert len(durations)==30
    totals={m:sum(r['arms'][m]['ms'] for r in main) for m in ['whole','reuse']}
    return dict(n=len(durations),seconds=round(sum(durations)/1000,5),correct=correct,identical=identical,
        stale=stale,reused=retained,extra_seconds_saved=round((sum(durations)-totals['reuse'])/1000,4),
        document_saving_percent=round(100*(1-totals['reuse']/sum(durations)),2))


if __name__=='__main__':
    print(json.dumps(compare(Path(sys.argv[1])),indent=2))
