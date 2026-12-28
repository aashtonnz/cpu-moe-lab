"""Does each reply already loop in its first 32 native tokens? Post hoc diagnostic."""
from itertools import groupby
import json
from pathlib import Path
import sys
from score97 import records,POLICY


def count(d):
    result={}
    rows=list(records(d))
    for m in POLICY:
        def longest(ids):
            return max((len(list(g)) for _,g in groupby(ids)),default=0)
        subset=[r for r in rows if r['method']==m]
        result[m]=dict(early=sum(longest(r['ids'][:32])>=4 for r in subset),
                       any_run=sum(longest(r['ids'])>=4 for r in subset),
                       max_run=max(longest(r['ids']) for r in subset))
    return result


if __name__=='__main__':
    print(json.dumps(count(Path(sys.argv[1])),indent=2))
