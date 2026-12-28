"""Paired timing of arithmetic only. Each cycle rebuilds the first note."""
from cases104 import *
from index104 import query,Memory
from statistics import median
from collections import defaultdict


def run(items,d):
    with (d/'cycles.jsonl').open('x') as f:
        for rep in range(24):
            for i,s in enumerate(items[:8]):
                for arm in ('index','rebuild')[::(-1 if (rep+i)%2 else 1)]:
                    mem=Memory()
                    for j,t in enumerate(s['turns'][:5]):
                        if arm=='rebuild':
                            mem=Memory()
                        r=query(mem,t['doc'],t['q'],None)
                        print(json.dumps([rep,i,j,arm,r['answer'],r['hits'],r['ns'],r['index_ns']],
                                         separators=(',',':')),file=f)


def report(d):
    sums=defaultdict(int)
    baseline={(r['i'],r['j'],r['m']):r for r in map(json.loads,(d/'trace.jsonl').read_text().splitlines())}
    rows=list(map(json.loads,(d/'cycles.jsonl').read_text().splitlines()))
    order=[(rep,i,j,m) for rep in range(24) for i in range(8)
           for m in ('index','rebuild')[::(-1 if (rep+i)%2 else 1)] for j in range(5)]
    for job,(rep,i,j,m,ans,hits,ns,partial) in zip(order,rows,strict=True):
        assert job==(rep,i,j,m) and 0<partial<=ns
        orig=baseline[i,j,m]
        assert (ans,hits)==(orig['answer'],orig['hits'])
        sums[rep,m,'total']+=ns
        sums[rep,m,'index']+=partial
        sums[rep,m,'initial' if j==0 else 'repeat' if j==1 else 'edits']+=ns
    def values(m,mode):
        return [sums[rep,m,mode] for rep in range(24)]
    out={m:{mode:round(median(values(m,mode))/1e6,5) for mode in ('total','index','initial','repeat','edits')}
         for m in ('index','rebuild')}
    out['faster_cycles']=sum(x<y for x,y in zip(values('index','total'),values('rebuild','total')))
    out['trace']=hashlib.sha256((d/'cycles.jsonl').read_bytes()).hexdigest()
    return out


if __name__=='__main__':
    d=Path(sys.argv[1])
    if len(sys.argv)>2:
        assert sys.argv[2]=='run'
        run(cases(),d)
    print(json.dumps(report(d),indent=2))
