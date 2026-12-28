"""One trained writer, a frozen guide, no verification pass."""
from cpu106 import *
from tokenizers import Tokenizer
from safetensors.torch import save_file,load_file
import torch
from torch import nn
import statistics
REF='aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4'
SEED=10611
torch.set_num_threads(1)


def decide(f):
    sweep=json.loads(f.read_text())
    assert sweep['model']==MODEL and sweep['train']==TRAIN
    rows=sweep['runs']
    assert len(rows)==18 and len(set((r['k'],r['r']) for r in rows))==18
    costs={}
    for k in (1,2,4,8,16,32):
        s=[r for r in rows if r['k']==k]
        assert sorted(r['r'] for r in s)==[0,1,2]
        assert all(len(r['ns'])*k==128 and min(r['ns'])>0 for r in s)
        costs[k]=statistics.median(sum(r['ns'])/128e6 for r in s)
    options=[k for k,x in costs.items() if k>1 and x<=8.]
    return costs,min(options) if options else min(range(2,33,2),key=lambda k:costs.get(k,float('inf')))


class Writer(nn.Module):
    def __init__(self,vocab):
        super().__init__()
        self.register_buffer('ids',vocab)
        self.register_buffer('mean',torch.zeros(1024))
        self.register_buffer('std',torch.ones(1024))
        self.emb=nn.Embedding(len(vocab)+1,64,padding_idx=len(vocab))
        self.init=nn.Linear(1024,128)
        self.gru=nn.GRU(64,128,batch_first=True)
        self.out=nn.Linear(128,len(vocab))

    def encode(self,t):
        i=torch.searchsorted(self.ids,t.contiguous())
        known=(i<len(self.ids))&(self.ids[i.clamp_max(len(self.ids)-1)]==t)
        return torch.where(known,i,len(self.ids))

    def begin(self,x,mask):
        z=((x-self.mean)/self.std).clamp(-6,6)
        return torch.tanh(self.init(z*mask)).unsqueeze(0)

    def forward(self,t,state):
        h,state=self.gru(self.emb(t),state)
        return self.out(h),state


def train(h,ref,d):
    assert sha(h)==TRAIN and sha(ref)==REF
    costs,k=decide(d/'sweep.json')
    torch.manual_seed(SEED)
    tok=Tokenizer.from_file(str(ref))
    r=read(h)
    vocab=torch.tensor(sorted(i for i in set(r['t'].tolist()) if '�' not in tok.decode([i])))
    model=Writer(vocab)
    x=torch.tensor(r['x'].copy())
    model.mean.copy_(x.mean(0))
    model.std.copy_(x.std(0).clamp_min(1e-5))
    y=model.encode(torch.tensor(r['t'].astype('int64')))
    start=torch.tensor(np.flatnonzero(r['q'][:1-k]==r['q'][k-1:]))
    opt=torch.optim.AdamW(model.parameters(),lr=.003)
    history=[]
    t=clock()
    for epoch in range(12):
        losses=[]
        for i in start[torch.randperm(len(start))].split(128):
            block=y[i[:,None]+torch.arange(k)]
            mask=(torch.rand(len(i),1)>.3).float()
            state=model.begin(x[i],mask)
            out,_=model(block[:,:-1],state)
            loss=nn.functional.cross_entropy(out.flatten(0,1),block[:,1:].reshape(-1),ignore_index=len(vocab))
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(),1.)
            opt.step()
            losses.append(loss.item())
        history.append(statistics.mean(losses))
        print(epoch,history[-1],flush=True)
    elapsed=clock()-t
    save_file(dict(sorted(model.state_dict().items())),d/'writer.safetensors')
    data=dict(seed=SEED,k=k,costs=costs,windows=len(start),vocab=len(vocab),positions=len(r),
              parameters=sum(p.numel() for p in model.parameters()),loss=history,ns=elapsed,
              torch=torch.__version__,numpy=np.__version__,weights=sha(d/'writer.safetensors'),
              sweep=sha(d/'sweep.json'),training=sha(h))
    (d/'fit.json').write_text(json.dumps(data,indent=2)+'\n')


def load(d):
    cfg=json.loads((d/'fit.json').read_text())
    assert cfg['weights']==sha(d/'writer.safetensors') and cfg['sweep']==sha(d/'sweep.json')
    assert cfg['k']==decide(d/'sweep.json')[1]
    data=load_file(d/'writer.safetensors')
    model=Writer(data['ids'])
    model.load_state_dict(data)
    return model.eval(),cfg['k']


if __name__=='__main__':
    train(*map(Path,sys.argv[1:]))
