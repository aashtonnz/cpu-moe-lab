"""Timing-only full-block lower work scenarios. No generated answers or scoring credit."""
import json
import sys
from decode97 import Path,backend,prompt,MASK
from validate97 import EXAMPLE


def probe(d,out):
    with backend(d,'block',out/'probe.log') as (tok,step):
        ids=tok.encode(prompt(EXAMPLE)).ids
        step(0,ids[:32],{31:1})
        step(32,ids[32:]+[MASK]*20,{31:1})
        samples=[]
        for rep in range(11):
            for kind in (['fill','save'] if rep%2==0 else ['save','fill']):
                ask={i:2 for i in range(32)} if kind=='fill' else {31:1}
                # Measure two fixed shapes against the same cached 64 positions.
                # Save uses real tokens and asks for one output row.
                data=[MASK]*32 if kind=='fill' else ids[:32]
                _,ms,_=step(64,data,ask)
                if rep:
                    samples.append(dict(shape=kind,ms=ms))
    (out/'probe.json').write_text(json.dumps(samples,indent=2)+'\n')


def budget(samples):
    import statistics as stats
    fill,save=[stats.median(x['ms'] for x in samples if x['shape']==s) for s in ('fill','save')]
    return dict(full_pass_ms=round(fill,2),cache_pass_ms=round(save,2),
                one_pass_rate=round(32000/fill,2),two_pass_rate=round(32000/(fill+save),2),
                passes_after_save_at_100=round((320-save)/fill,3))


if __name__=='__main__':
    if len(sys.argv)==3:
        probe(Path(sys.argv[1]),Path(sys.argv[2]))
    print(json.dumps(budget(json.loads((Path(sys.argv[-1])/'probe.json').read_text())),indent=2))
