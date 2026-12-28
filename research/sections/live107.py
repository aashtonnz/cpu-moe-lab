from engine107 import *


def items():
    return json.loads((ROOT/'tasks.json').read_text())


def requests():
    return [c['source']+'\nLatest update: '+q for c in items() for q in c['updates']]


def jobs():
    rows=[(i,m) for i in range(len(requests())) for m in ARMS]
    random.Random(10704).shuffle(rows)
    return rows


def main(a,b,d):
    tasks=requests()
    meta=dict(base=BASE,lock=sha(ROOT/'lock.sha256'),binary=sha(EXE),small=SMALL,large=LARGE,
              platform=platform.platform(),python=platform.python_version(),threads=4,accelerator=None)
    begin=now()
    with backend(a,b,d/'backend.log') as child:
        meta['verify_load_ns']=now()-begin
        for m in ['direct','batch','large']:
            run(child,m,'A pottery group is arranging a spring display.',8)
        meta['warm_ns']=now()-begin
        with (d/'live.jsonl').open('x') as f:
            for pos,(i,m) in enumerate(jobs()):
                r=run(child,m,tasks[i],320 if m in ('large','direct') else 80)
                print(json.dumps(dict(i=i,**r),separators=(',',':')),file=f,flush=True)
                print(pos+1,'of',len(jobs()),flush=True)
    meta['trace']=sha(d/'live.jsonl')
    (d/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
