"""Never pass answer keys or grading constraints to the editing system."""
from engine105 import *
from launch98 import call
import random,platform,subprocess

BASE='8d6c722832320b350d5b90b84441a2838fd6a8c5'
ARMS=['copy','l_direct','l_patch','q_direct','q_patch']


def items():
    return json.loads((ROOT/'tasks.json').read_text())


def requests():
    return [dict(draft=x['draft'],brief=x['brief'],update=u) for x in items() for u in x['updates']]


def jobs():
    out=[(i,m) for i in range(len(requests())) for m in ARMS]
    random.Random(10501).shuffle(out)
    return out


def main(weights,d):
    paths=[]
    for repo,rev,name,h in MODELS.values():
        p=weights/name
        assert sha(p)==h
        paths.append(p)
    d.mkdir(parents=True,exist_ok=True)
    cases=requests()
    meta=dict(base=BASE,lock=sha(ROOT/'lock.sha256'),binary=sha(EXE),models=MODELS,
              python=platform.python_version(),threads=4,system=platform.platform(),gpu=None)
    with (d/'trace.jsonl').open('x') as f,(d/'backend.log').open('xb') as log:
        start=now()
        with subprocess.Popen([EXE,*paths],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log) as child:
            assert child.stdout.readline()==b'ready\n'
            meta['load_ns']=now()-start
            for m in ('l','q'):
                call(child,m,'Write one sentence about a river.',36,now())
            meta['warm_ns']=now()-start
            for k,(i,m) in enumerate(jobs()):
                r=run(child,cases[i],m)
                print(json.dumps(dict(i=i,m=m,**r),separators=(',',':'),ensure_ascii=False),file=f,flush=True)
                print(k+1,'of 40',round(r['end_ns']/1e9,2),flush=True)
            child.stdin.close()
            assert child.wait()==0
    meta['trace']=sha(d/'trace.jsonl')
    (d/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
