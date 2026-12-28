"""Fit matched intent classifiers from normalized synthetic sentences."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from examples import training
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'meaning'))
from classify import Encoder, features


def classifier(x,labels,c,scaler=None):
    model=LogisticRegression(C=c,max_iter=800).fit(x,labels)
    w=model.coef_
    b=model.intercept_
    if scaler:
        w=w/scaler.scale_
        b=b-w@scaler.mean_
    return dict(labels=model.classes_.tolist(),weights=w.tolist(),bias=b.tolist())


def fit(path):
    start=time.perf_counter()
    data=training()
    texts=[s for s,_ in data]
    labels=dict(intent=[i for _,(i,a) in data],action=[a for _,(i,a) in data],
                joint=[i+' '+a for _,(i,a) in data])
    digest=hashlib.sha256(json.dumps(data).encode()).hexdigest()
    enc=Encoder(path/'encoder')
    x=np.vstack([enc.encode(texts[i:i+16]) for i in range(0,len(texts),16)])
    scale=StandardScaler()
    z=scale.fit_transform(x)
    vectors=DictVectorizer()
    words=vectors.fit_transform([{w:1 for w in features(s)} for s in texts])
    model=dict(digest=digest,seed=571,count=len(texts),vocab=vectors.vocabulary_,
               neural={k:classifier(z,v,.15,scale) for k,v in labels.items()},
               words={k:classifier(words,labels[k],10) for k in ('intent','action')})
    (path/'model.json').write_text(json.dumps(model,separators=(',',':'))+'\n')
    print(len(data),digest,len(model['vocab']),round(time.perf_counter()-start,3))


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('folder',type=Path)
    fit(ap.parse_args().folder)
