"""Check the extra cases and reconstruct the selection from raw observations."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
import sys

import audit84
import complete
import study80
import study84


def verify(pair):
    case,row = pair
    n = audit84.check(pair)
    assert len(row['use'])==len(study84.BUDGETS)
    for b,decision in zip(study84.BUDGETS,row['use'],strict=True):
        data = {int(x,16):y for x,y in row['evidence'] if y is not None}
        for q in row['records']['adaptive']['trace'][:b]:
            if q['answer'] is not None:
                data[int(q['actual'],16)] = q['answer']
        methods = row['points'][str(b)]
        m = methods['adaptive']['model']
        diagram = methods['replay']['model']['model']
        # A pair with opposite answers differing in one fact proves relevance.
        relevant = {x^y for x,a in data.items() for y,c in data.items() if a!=c and (x^y).bit_count()==1}
        assert relevant=={1<<i for i in diagram['features']}
        mask = sum(relevant)
        table = {(x&mask,y) for x,y in data.items()}
        covered = len(table)==len({x for x,y in table})==2**len(relevant)
        required = m.get('roots',0)
        for part in m.get('parts',[]):
            required |= part['required']
        if m['kind']=='multiple' and m['rule']['kind']=='routes':
            required |= m['rule']['roots']
            for block in m['rule']['blocks']:
                required |= block
        assert decision==(m['kind']!='diagram' and covered and required & mask==required)
        if decision:
            for x,y in table:
                assert audit84.read(methods['replay']['model'],[],x)=='NY'[y]
    return n


def run(root):
    folder = root/'trial'
    cases = list(complete.subjects())
    with (folder/'subjects.jsonl').open() as f:
        assert list(map(json.loads,f))==json.loads(json.dumps(cases))
    with (folder/'results.jsonl').open() as f:
        rows = list(map(json.loads,f))
    assert len(cases)==len(rows)==244
    seen = set()
    for d in (*study84.DRAWS,'trial'):
        with (root/d/'subjects.jsonl').open() as f:
            seen.update(json.dumps(json.loads(line)['test']['edges']) for line in f)
    assert len(seen)==700
    assert complete.summarize(rows)==json.loads((folder/'scores.json').read_text())
    with ProcessPoolExecutor(max_workers=3,initializer=study80.init) as pool:
        n = sum(pool.map(verify,zip(cases,rows,strict=True)))
    print('Trial',len(rows),'problems,',len(rows)*3*48,'charged attempts,',len(rows)*6,
          'selector decisions and',n,'entries into separate or diagram mode checked')


if __name__=='__main__':
    run(Path(sys.argv[1]))
