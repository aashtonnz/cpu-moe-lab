"""Fit paired wording classifiers. All examples are generated locally."""
import argparse
import hashlib
import json
from pathlib import Path
import time
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.feature_extraction import DictVectorizer
from sklearn.preprocessing import StandardScaler
from classify import Encoder, features
from phrases import generate


def fit(folder):
    encoder=Encoder(folder/'encoder')
    models={}
    for k,pos,neg in generate():
        start=time.perf_counter()
        texts=pos+neg
        labels=np.arange(len(texts))<len(pos)
        vocab=DictVectorizer()
        terms=vocab.fit_transform([{w:1 for w in features(t)} for t in texts])
        lexical=LogisticRegression(C=10,max_iter=600).fit(terms,labels)
        x=np.vstack([encoder.encode(texts[i:i+16]) for i in range(0,len(texts),16)])
        scaler=StandardScaler()
        z=scaler.fit_transform(x)
        contextual=LogisticRegression(C=.2,max_iter=600).fit(z,labels)
        coef=contextual.coef_[0]/scaler.scale_
        models[k]=dict(words=sorted(set(' '.join(pos).split())),
                       terms=dict(zip(vocab.get_feature_names_out(),lexical.coef_[0].tolist())),
                       intercept=float(lexical.intercept_[0]),coef=coef.tolist(),
                       bias=float(contextual.intercept_[0]-coef@scaler.mean_),
                       digest=hashlib.sha256('\n'.join(texts).encode()).hexdigest())
        print(k,len(pos),len(neg),round(time.perf_counter()-start,3),flush=True)
    (folder/'weights.json').write_text(json.dumps(models,sort_keys=True)+'\n')


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('folder',type=Path)
    fit(ap.parse_args().folder)
