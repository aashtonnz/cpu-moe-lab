"""Time the same complete answers and a separate question-order check."""
import platform
from time import perf_counter_ns as now
import random
import subprocess
import tokenizers
import transformers
from safetensors.torch import load_file
from net101 import (Path,ROOT,sys,torch,json,sha,init,prepare,encode,select,Joint)
from synth101 import request

sys.path.insert(0,str(ROOT.parent/'current'))
from read100 import parse,spans,direct,read,train,write,MODELS,call
from launch98 import EXE

BASE='761539143a3c6478dd300cc267fd07854ec56da1'
ARMS=['joint','qa','order','q','given']


def cases():
    out=[]
    for block,kind,name,roles,versions in json.loads((ROOT/'pairs.json').read_text()):
        for version,(note,key) in zip('AB',versions,strict=True):
            out.append(dict(group=block,kind=kind,version=version,name=name,roles=roles,
                            request=request(name,roles),source=note,key=key))
    return out


def schedule(tasks):
    jobs=[(i,m) for i in range(len(tasks)) for m in ARMS]
    random.Random(10103).shuffle(jobs)
    return jobs


def position(name,note):
    opts=[x for x in spans(name,note)[1:] if ' ' in x['value']]
    return [dict(value=x['value'],span=x['offsets'][0]) for x in opts[:2]]+[
        dict(value=None,span=None) for _ in range(max(0,2-len(opts)))]


class Reader:
    def __init__(self,path,d,web):
        torch.set_num_threads(4)
        torch.set_num_interop_threads(1)
        prepare(path)
        start=now()
        self.qa,self.tok=init(path)
        self.qa_ns=now()-start
        start=now()
        self.joint=Joint(init(path)[0]).eval()
        trained=load_file(str(d/'adapter.safetensors'))
        assert set(trained)=={k for k,p in self.joint.named_parameters() if p.requires_grad}
        self.joint.load_state_dict(trained,strict=False)
        self.joint_ns=now()-start
        start=now()
        self.writer=train(read(web,'train'))
        self.writer_ns=now()-start

    @torch.inference_mode()
    def run(self,m,question,note,child=None,given=None):
        start=now()
        if m=='q':
            a=call(child,m,direct(question,note),96,start)
            return dict(text=bytes.fromhex(a['hex']).decode(errors='replace').strip(),response=a,ns=a['end_ns'])
        name,roles=parse(question)
        if m=='joint':
            items=[dict(request=question,roles=roles,source=note)]
            args,q,valid,_,enc=encode(self.tok,items)
            pred=self.joint(args,q,valid)
            picks=select(pred[0],enc[0],note)
            positions=args['input_ids'].numel()
        elif m=='qa':
            items=[dict(request=f'Who is the current {r} of {name}?',roles=[r],source=note) for r in roles]
            args,_,_,_,enc=encode(self.tok,items)
            result=self.qa(**args)
            logits=torch.stack([result.start_logits,result.end_logits],1)
            picks=[select(s[None],e,note)[0] for s,e in zip(logits,enc)]
            positions=args['input_ids'].numel()
        elif m=='order':
            picks=position(name,note)
            positions=0
        elif m=='given':
            picks=[dict(value=x) for x in given]
            positions=0
        else:
            raise ValueError(m)
        facts=[[name,r,x['value']] for r,x in zip(roles,picks,strict=True)]
        read_ns=now()-start
        text,_=write(self.writer,facts)
        text.encode()
        return dict(text=text,picks=picks,positions=positions,ns=now()-start,read_ns=read_ns)


def main(path,web,weights,d):
    fit=json.loads((d/'fit.json').read_text())
    assert fit['sha']==sha(d/'adapter.safetensors') and fit['lock']==sha(ROOT/'fit.sha256')
    paths=[weights/f for _,_,f,_ in MODELS.values()]
    for p,(_,_,_,h) in zip(paths,MODELS.values()):
        assert sha(p)==h
    tasks=cases()
    reader=Reader(path,d,web)
    meta=dict(base=BASE,exe=sha(EXE),models=MODELS,fit=sha(d/'fit.json'),
              python=platform.python_version(),platform=platform.platform(),gpu=None,threads=4,
              tokenizers=tokenizers.__version__,transformers=transformers.__version__,
              lock=sha(ROOT/'lock.sha256'),writer_ns=reader.writer_ns,qa_ns=reader.qa_ns,joint_ns=reader.joint_ns)
    with (d/'trace.jsonl').open('x') as f,(d/'backend.log').open('wb') as log:
        start=now()
        with subprocess.Popen([EXE,*paths],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log) as child:
            assert child.stdout.readline()==b'ready\n'
            meta['backend_ns']=now()-start
            for m in ARMS:
                reader.run(m,'Give the current author and editor of Ice Wall.',
                           'Amy West wrote Ice Wall. Ken Green edited it.',child,
                           ['Amy West','Ken Green'] if m=='given' else None)
            for k,(i,m) in enumerate(schedule(tasks)):
                t=tasks[i]
                res=reader.run(m,t['request'],t['source'],child,t['key'] if m=='given' else None)
                print(json.dumps(dict(i=i,m=m,**res),ensure_ascii=False),file=f,flush=True)
                if k%16==15:
                    print(k+1,'jobs complete',flush=True)
            child.stdin.close()
            assert child.wait()==0
    with (d/'reverse.jsonl').open('x') as f:
        for i,t in enumerate(tasks):
            for m in ('order','qa','joint'):
                question=request(t['name'],t['roles'][::-1])
                res=reader.run(m,question,t['source'])
                print(json.dumps(dict(i=i,m=m,**res),ensure_ascii=False),file=f)
    meta['raw']={name:sha(d/name) for name in ('trace.jsonl','reverse.jsonl')}
    (d/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
