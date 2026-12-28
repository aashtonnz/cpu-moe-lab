from fit108 import *
ARMS={'dense':'plain','p75':'plain','p25':'plain','masked':'fixed','profile':'profile',
      'prompt':'prompt','current':'current','qwen':'plain'}
BRIEF=' Write a single paragraph of 35 to 60 words. Include all requested details. No headings, lists or extra facts.'
DECIDE=' Answer exactly YES or NO.'


def items():
    return json.loads((ROOT/'tasks.json').read_text())


def questions():
    return [t['base']+' '+v+' '+t['request']+(BRIEF if t['write'] else DECIDE) for t in items() for v in t['versions']]


def jobs():
    rng=random.Random(10802)
    groups=list(ARMS)
    rng.shuffle(groups)
    order=list(range(len(questions())))
    rng.shuffle(order)
    return groups,order


def run(model,qwen,d):
    assert sha(model)==SMALL and sha(qwen)==QWEN
    fit=json.loads((d/'fit.json').read_text())
    assert fit['binary']==sha(EXE) and fit['model']==SMALL
    paths={'p75':d/'75.gguf','p25':d/'25.gguf','qwen':qwen}
    for pct in ['25','75']:
        assert sha(paths['p'+pct])==fit['models'][pct]['model']
        assert sha(d/(pct+'.mask'))==fit['models'][pct]['mask']
    groups,order=jobs()
    qs=questions()
    meta=dict(base=BASE,fit=sha(d/'fit.json'),large=QWEN,binary=sha(EXE),lock=sha(ROOT/'lock.sha256'),
              system=platform.platform(),python=platform.python_version(),numpy=np.__version__,
              gpu=None,threads=4,setup={})
    with (d/'live.jsonl').open('x') as out:
        for j,arm in enumerate(groups):
            mode=ARMS[arm]
            aux=d/'25.mask' if mode=='fixed' else d/'sample.bin'
            start=now()
            with server(paths.get(arm,model),mode,aux,d/(arm+'.log')) as p:
                load=now()-start
                ask(p,-1,'Name a tree that grows in Europe.',10,arm=='qwen')
                meta['setup'][arm]=[load,now()-start]
                for z,i in enumerate(order):
                    row=ask(p,i,qs[i],96 if items()[i//2]['write'] else 12,arm=='qwen')
                    print(json.dumps(dict(m=arm,**row),separators=(',',':')),file=out,flush=True)
                    print(j*len(order)+z+1,'of',len(qs)*len(groups),flush=True)
    meta['files']={f:sha(d/f) for f in ['live.jsonl','sample.bin','weights.json','energy.bin']}
    (d/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
