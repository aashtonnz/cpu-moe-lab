"""Post-run comparison. Replayed choices count answers only, never simulated time."""
from pathlib import Path
import json
import sys
from collections import Counter
from data102 import sessions


def pairs(data):
    ts=sessions()
    idx={(r['i'],r['j'],r['m']):r for r in data['rows']}
    combined=[]
    totals=Counter()
    reasons={}
    for i in range(8):
        for j in range(5):
            fast,qwen,live=[idx[i,j,m] for m in ('fast','qwen','select')]
            call='call' in live
            f,q,s=fast['pass'],qwen['pass'],live['pass']
            state=('both' if q else 'fast') if f else ('qwen' if q else 'neither')
            totals[state]+=1
            totals['fixed']+=call and not f and s
            totals['spoiled']+=call and f and not s
            totals['missed_rescue']+=not call and not f and q
            totals['protected']+=not call and f and not q
            totals['new_prompt_positions']=totals.get('new_prompt_positions',0)
            if call:
                totals['new_prompt_positions']+=qwen['call']['kept']-live['call']['kept']
                totals['direct_ms_on_calls']+=qwen['ms']
                totals['live_ms_on_calls']+=live['ms']
            else:
                totals['direct_ms_on_skips']+=qwen['ms']
                totals['live_ms_on_skips']+=live['ms']
            combined.append(dict(i=i,j=j,state=state,call=call,fast=f,qwen=q,live=s))
            for rule,go in [('all',call),('cue_or_gap',live['reason'] in ('reasoning cue','narrow margin')),
                            ('cue',live['reason']=='reasoning cue')]:
                ctr=reasons.setdefault(rule,Counter())
                ctr['direct_calls']+=go
                ctr['passes']+=q if go else f
    return dict(totals=totals,oracle=40-totals['neither'],replays=reasons,rows=combined)


if __name__=='__main__':
    print(json.dumps(pairs(json.loads(Path(sys.argv[1]).read_text())),separators=(',',':')))
