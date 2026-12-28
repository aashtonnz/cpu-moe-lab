"""One resident CPU backend. No output from a previous job is reused."""
from pathlib import Path
import hashlib
import json
import platform
import random
import subprocess
import sys
from time import perf_counter_ns as now

ROOT=Path(__file__).parent
EXE=Path('build-stage2/out/writers')
BASE='5482e5306f6ea3b81beb08da3632d787ab0c2368'
MODELS={
 's':('bartowski/SmolLM2-135M-Instruct-GGUF','09816acd5d99df7be770d85ea30822623dab342c',
      'SmolLM2-135M-Instruct-Q4_K_M.gguf','2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d'),
 'l':('LiquidAI/LFM2.5-350M-GGUF','657e078c94084481950a2d555a941481f715536b',
      'LFM2.5-350M-QAD-Q4_0.gguf','3d10b6ab8fc91a919534b9558e266255aca0bbc7f6d015963599aa9e74e05b1d'),
 'q':('unsloth/Qwen3-4B-Instruct-2507-GGUF','a06e946bb6b655725eafa393f4a9745d460374c9',
      'Qwen3-4B-Instruct-2507-Q4_K_M.gguf','3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597')}
ARMS=['s','s+given','s+live','l','l+given','l+live','q']
REQUEST='Use 100 to 160 words. Write only the finished message. Use the facts below and do not invent details.'
PLAN='Prepare a factual plan for another writer. Resolve the rule or calculation. Output one line of key=value fields separated by |. Include current facts, the conclusion and one practical suggestion. Mark unknowns. No prose. Maximum 60 words.'


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def tasks():
    cases=[]
    for item in json.loads((ROOT/'tasks.json').read_text()):
        left,rest=item['source'].split('{')
        options,right=rest.split('}')
        for j,option in enumerate(options.split('|')):
            cases.append(dict(name=item['name'],brief=item['brief'],source=left+option+right,
                              given=item['plans'][j],key=item['keys'][j]))
    return cases


def jobs():
    jobs=[(i,m) for i in range(len(tasks())) for m in ARMS]
    random.Random(9801).shuffle(jobs)
    return jobs


def chat(m,body):
    prefix=('<|im_start|>system\nYou are a helpful AI assistant named SmolLM, trained by Hugging Face<|im_end|>\n'
            if m=='s' else '')
    return (prefix+'<|im_start|>user\n'+body+'<|im_end|>\n<|im_start|>assistant\n').encode()


def prepare(case,note,plan=False):
    return case['brief']+'\n'+(PLAN if plan else REQUEST)+'\nFacts: '+note


def call(child,m,body,limit,start):
    raw=chat(m,body)
    child.stdin.write(f'{m} {limit} {len(raw)}\n'.encode()+raw)
    child.stdin.flush()
    events=[]
    text=bytearray()
    while True:
        line=child.stdout.readline()
        ns=now()-start
        if line.startswith(b'end '):
            _,length,stop,kib=line.split()
            return dict(prompt=int(length),digest=hashlib.sha256(raw).hexdigest(),stop=stop.decode(),
                        end_ns=ns,kib=int(kib),events=events,hex=text.hex())
        if not line:
            raise RuntimeError('Unexpected backend exit')
        token,piece=line.decode().rstrip('\n').split(' ')
        text.extend(bytes.fromhex(piece))
        events.append([int(token),len(text),ns])


def run(child,i,method,case):
    clock=now()
    plan=None
    if method.endswith('+live'):
        plan=call(child,'q',prepare(case,case['source'],True),96,clock)
        note=bytes.fromhex(plan['hex']).decode(errors='replace').strip()
    else:
        note=case['given' if method.endswith('+given') else 'source']
    response=call(child,method[0],prepare(case,note),384,clock)
    return dict(i=i,method=method,plan=plan,response=response)


def main(folder,d):
    paths=[]
    for repo,rev,filename,digest in MODELS.values():
        path=folder/filename
        assert sha(path)==digest
        paths.append(path)
    d.mkdir(parents=True,exist_ok=True)
    meta=dict(base=BASE,models=MODELS,lock=sha(ROOT/'lock.sha256'),binary=sha(EXE),system=platform.platform(),
              python=platform.python_version(),threads=4,accelerator=None)
    cases=tasks()
    path=d/'trace.jsonl'
    with (d/'engine.log').open('xb') as log,path.open('x') as out:
        begin=now()
        with subprocess.Popen([EXE,*paths],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log) as child:
            assert child.stdout.readline()==b'ready\n'
            meta['load_ns']=now()-begin
            for m in MODELS:
                call(child,m,'Write one short sentence about a river.',36,now())
            meta['load_warm_ns']=now()-begin
            for k,(i,method) in enumerate(jobs()):
                row=run(child,i,method,cases[i])
                print(json.dumps(row,separators=(',',':')),file=out,flush=True)
                print(k+1,round(row['response']['end_ns']/1e9,3),flush=True)
            child.stdin.close()
            assert child.wait()==0
    meta['trace']=sha(path)
    (d/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
