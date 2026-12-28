"""Follow-up after observing a prior answer on an edited passage. No prefix retained."""
import json
import sys
import subprocess
from pathlib import Path
from engine102 import Session,MODELS,BACKEND,sha
from data102 import sessions


def generate(weights,d):
    path=weights/MODELS['q'][2]
    assert sha(path)==MODELS['q'][3]
    assert sha(BACKEND)==json.loads((d/'meta.json').read_text())['exe']
    with (d/'reset.jsonl').open('x') as f,(d/'reset.log').open('wb') as log:
        with subprocess.Popen([BACKEND,path,'/dev/stdin','/dev/stdout'],stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE,stderr=log) as child:
            for i,s in enumerate(sessions()):
                t=s['turns'][-1]
                row=Session(None,child).reply('qwen',t['doc'],t['question'])
                print(json.dumps(dict(i=i,**row)),file=f,flush=True)
            child.stdin.close()
            assert child.wait()==0


def report(d):
    prior={r['i']:r for r in map(json.loads,(d/'trace.jsonl').read_text().splitlines())
           if r['m']=='qwen' and r['j']==4}
    rows=list(map(json.loads,(d/'reset.jsonl').read_text().splitlines()))
    assert [r['i'] for r in rows]==list(range(8))
    result=[]
    for r in rows:
        a=r['call']
        old=prior[r['i']]['call']
        assert a['reset'] and a['kept']==a['common']==0 and a['prompt']==old['prompt'] and a['n']==old['n']
        assert bytes.fromhex(a['hex']).decode(errors='replace').strip()==r['answer']
        same=all(a[k]==old[k] for k in ('ids','hex','stop'))
        result.append(dict(i=r['i'],matching=same,answer=r['answer'],stop=a['stop']))
    return dict(trace=sha(d/'reset.jsonl'),matching=sum(x['matching'] for x in result),rows=result)


if __name__=='__main__':
    args=list(map(Path,sys.argv[1:]))
    if len(args)==2:
        generate(*args)
    print(json.dumps(report(args[-1]),indent=2))
