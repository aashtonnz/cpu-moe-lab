"""Hindsight only. Minimum time for each answer count on these fixed traces."""
from pathlib import Path
import json
import sys


def frontier(rows,arms):
    paths={0:(0.,'')}
    for row in rows:
        next_paths={}
        for m in arms:
            r=row['answers'][m]
            for count,(ms,path) in paths.items():
                n=count+int(r['full'])
                pair=(ms+r['ms'],path+m)
                next_paths[n]=min(next_paths.get(n,pair),pair)
        paths=next_paths
    return {str(n):dict(seconds=round(ms/1000,4),choices=path) for n,(ms,path) in sorted(paths.items())}


if __name__=='__main__':
    rows=json.loads(Path(sys.argv[1]).read_text())['records']
    print(json.dumps({m:frontier(rows,m) for m in ['SB','SBL','SBWL']},indent=2))
