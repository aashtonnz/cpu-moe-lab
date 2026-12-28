"""Post hoc cap sensitivity. No change to the four primary arms."""
from pathlib import Path
import json
import sys
import decode97 as dec
from score97 import records,question,tasks


def extend(d,weights):
    dec.LIMIT=256
    with dec.backend(weights,'serial',d/'extension.log') as (tok,step), (d/'extension.jsonl').open('x') as f:
        dec.run(tok,step,'Write a very short message wishing a colleague good luck on a job interview tomorrow.','serial')
        for row in records(d):
            if row['method']!='serial' or row['stop']!='cap':
                continue
            reply=dec.run(tok,step,question(tasks()[row['i']],row['v']),'serial')
            assert reply['ids'][:64]==row['ids']
            reply.update(i=row['i'],v=row['v'],key=row['key'])
            print(json.dumps(reply,separators=(',',':')),file=f,flush=True)


def verify(d):
    new=list(map(json.loads,(d/'extension.jsonl').read_text().splitlines()))
    prior={r['key']:r for r in records(d) if r['method']=='serial' and r['stop']=='cap'}
    assert len(new)==len(prior) and set(prior)=={r['key'] for r in new}
    for r in new:
        old=prior[r['key']]
        assert (old['i'],old['v'])==(r['i'],r['v']) and old['ids']==r['ids'][:64]
        assert r['stop']=='end' or len(r['ids'])==256
    return new


if __name__=='__main__':
    d=Path(sys.argv[1])
    if len(sys.argv)==3:
        extend(d,Path(sys.argv[2]))
    for r in verify(d):
        print(r['key'],r['i'],r['v'],r['stop'],len(r['ids']),repr(r['text']))
