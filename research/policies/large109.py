"""Use the frozen runner unchanged except for the identity of the model file."""
import sys
from pathlib import Path
import run109,score109,json
LARGE='00941f5286d5ce3cbfe809c65a42ce8f090ca7c9644dcaad812901aefe56816f'

def select():
    for line in (run109.ROOT/'reference.sha256').read_text().splitlines():
        h,file=line.split()
        assert run109.sha(run109.ROOT.parents[1]/file)==h
    run109.MODEL=score109.MODEL=LARGE

if __name__=='__main__':
    select()
    if sys.argv[1]=='run':
        run109.run(*map(Path,sys.argv[2:]))
    elif sys.argv[1]=='score':
        print(json.dumps(score109.score(Path(sys.argv[2])),separators=(',',':')))
    else:
        raise ValueError('mode')
