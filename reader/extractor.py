"""Train a CPU token classifier. Decode a single contiguous phrase in one sentence."""
import argparse
import hashlib
import json
import platform
import random
import re
import time
from pathlib import Path

import numpy as np
from questions import rank,source,WORD,STOP
from metrics import measure

TOKEN=re.compile(r"\w+(?:[.'’-]\w+)*|[^\w\s]")
FUNCTION="of the in to at as by for from on with and or was is were has a an its into that which his during named called between".split()
TYPES="who whom whose when where what why which".split()


def kind(t):
    if not t:return 0
    if t[0].isdigit():return 1
    if t.isupper():return 2
    if t[0].isupper():return 3
    if t.lower() in STOP:return 4
    if t.isalpha():return 5
    if t==',':return 6
    if t in '()[]':return 7
    if t in '.?!':return 8
    return 9


def stem(t):
    return re.sub('(ing|ed|es|s)$','',t) if len(t)>4 else t


def features(text,question):
    chunks,order,relevance=rank(text,question)
    qw=WORD.findall(question.lower())
    words=set(qw)
    focus=words-STOP
    stems={stem(w) for w in focus}
    qtype=[int(w in words) for w in TYPES]+[
        int('how' in words),int(bool(words & {'number','many','much','percent','amount','long','far','old'})),
        int(bool(words & {'year','when','date','month','century','time','day'})),
        int(bool(words & {'where','city','place','country','region','state'})),
        int(bool(words & {'name','called','named'})),len(qw)]
    rows=[]
    spans=[]
    for pos,j in enumerate(order[:2]):
        base,sentence=chunks[j]
        parts=list(TOKEN.finditer(sentence))
        if not parts:continue
        orig=[p.group() for p in parts]
        lower=[t.lower() for t in orig]
        kinds=list(map(kind,orig))
        hit=[int(w in focus) for w in lower]
        count=len(orig)
        common=qtype+[pos,j,len(chunks),count,relevance[j],sum(hit),len(focus & set(lower))/max(1,len(focus))]
        for i,w in enumerate(lower):
            left=lower[i-1] if i else ''
            right=lower[i+1] if i+1<count else ''
            f=common+[i,count-i-1,len(w),int(w in words),int(w in STOP),int(stem(w) in stems),
                int(w.isdigit() and len(w)==4),int(w in qw[1:3]),int(w in qw[-2:]),
                int(left in words),int(right in words),int(left in focus),int(right in focus),
                int(left in qw[-1:]),int(right in qw[1:3])]
            f.extend(kinds[k] if 0<=k<count else 0 for k in range(i-2,i+3))
            for width in (3,7,14):
                f.extend((sum(hit[max(0,i-width):i]),sum(hit[i+1:i+width+1])))
            f.extend(int(left==a) for a in FUNCTION)
            f.extend(int(w==a) for a in ('of','the','and','a','in','is','was','by','to','for'))
            f.extend([int(right=='of'),int(right=='and'),int(right in ('is','was','are','were'))])
            rows.append(f)
            spans.append((base+parts[i].start(),base+parts[i].end(),j))
    if not rows:raise ValueError('Empty passage')
    return np.asarray(rows,dtype=np.float32),spans


def training_rows(folder):
    docs=source(folder,'train')
    rng=random.Random(3581)
    rng.shuffle(docs)
    def sample(articles,n):
        pool=[(p['context'],q) for d in articles for p in d['paragraphs'] for q in p['qas']]
        return rng.sample(pool,n)
    return sample(docs[:-50],8000),sample(docs[-50:],400)


def decode(text,spans,logits,offset):
    # Maximum sum over at most 12 adjacent tokens. The offset is selected on calibration.
    best=-float('inf')
    for i,(_,_,j) in enumerate(spans):
        score=0.
        for k in range(i,min(len(spans),i+12)):
            if spans[k][2]!=j:break
            score+=float(logits[k])+offset
            if score>best:
                best,start,end=score,i,k
    answer=text[spans[start][0]:spans[end][1]]
    # Use the mean token logit as the confidence score for this span.
    confidence=float(logits[start:end+1].mean())
    return answer,confidence


def predict(model,X):
    # Portable numeric trees. No execution of pickled estimator objects.
    result=np.full(len(X),model['initial'],float)
    for tree in model['trees']:
        idx=np.zeros(len(X),dtype=np.int32)
        for _ in range(model['depth']):
            n=tree[idx]
            idx=np.where(X[np.arange(len(X)),n[:,1].astype(int)]<=n[:,2],n[:,3],n[:,4]).astype(np.int32)
        result+=tree[idx,0]
    return result


def read_model(path):
    m=json.loads(path.read_text())
    m['trees']=[np.array(t) for t in m['trees']]
    return m


def answer(model,text,question):
    X,spans=features(text,question)
    return decode(text,spans,predict(model,X),model['offset'])


def train(folder):
    import sklearn
    from sklearn.ensemble import HistGradientBoostingClassifier
    trainset,cal=training_rows(folder)
    xx=[]; yy=[]
    for text,q in trainset:
        x,spans=features(text,q['question'])
        a=q['answers'][0]
        start=a['answer_start']
        stop=start+len(a['text'])
        y=[int(lo<stop and hi>start) for lo,hi,_ in spans]
        xx.append(x); yy.extend(y)
    X=np.concatenate(xx)
    print('Training',X.shape,flush=True)
    del xx
    clf=HistGradientBoostingClassifier(max_iter=90,max_depth=6,max_leaf_nodes=24,learning_rate=.12,
              min_samples_leaf=40,max_bins=64,early_stopping=False,random_state=3581)
    clf.fit(X,yy)
    trees=[]
    for group in clf._predictors:
        tree=[]
        for i,n in enumerate(group[0].nodes):
            if n['is_leaf']:
                tree.append([float(n['value']),0,0,i,i])
            else:
                tree.append([0,int(n['feature_idx']),float(n['num_threshold']),int(n['left']),int(n['right'])])
        trees.append(tree)
    path=folder/'extractor.json'
    model=dict(initial=float(clf._baseline_prediction.item()),depth=6,trees=trees,
               n_rows=len(yy),sklearn=sklearn.__version__,numpy=np.__version__,python=platform.python_version())
    path.write_text(json.dumps(model))
    test=read_model(path)
    np.testing.assert_allclose(predict(test,X[:2000]),clf.decision_function(X[:2000]),atol=1e-8)
    grid={i/4:[] for i in range(-4,15)}
    for text,q in cal:
        x,spans=features(text,q['question'])
        z=clf.decision_function(x)
        for k in grid:
            raw,_=decode(text,spans,z,k)
            grid[k].append(sum(measure(raw,[a['text'] for a in q['answers']]))/2)
    model['offset']=max(grid,key=lambda v:sum(grid[v]))
    model['calibration']={str(k):float(np.mean(v)) for k,v in grid.items()}
    print('Offset',model['offset'],flush=True)
    path.write_text(json.dumps(model,separators=(',',':'))+'\n')
    (folder/'splits.json').write_text(json.dumps({k:[q['id'] for _,q in batch]
        for k,batch in [('train',trainset),('calibration',cal)]})+'\n')


def evaluate(folder):
    rows=json.loads((folder/'questions.json').read_text())
    model=read_model(folder/'extractor.json')
    answer(model,'The laboratory opened in Brighton in 2007.','Where did it open?')
    out=[]
    for r in rows:
        wall=time.perf_counter_ns()
        start=time.process_time_ns()
        raw,confidence=answer(model,r['text'],r['q'])
        cpu=(time.process_time_ns()-start)/1e6
        out.append(dict(id=r['id'],answer=raw,confidence=confidence,cpu_ms=cpu,
                        wall_ms=(time.perf_counter_ns()-wall)/1e6))
    from report import schedule
    start=time.process_time_ns()
    schedule(out)
    share=(time.process_time_ns()-start)/1e6/96
    for r in out:r['rank_share_ms']=share
    (folder/'direct.json').write_text(json.dumps(out,indent=2)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('--train',action='store_true')
    args=p.parse_args()
    if args.train:train(args.folder)
    evaluate(args.folder)
