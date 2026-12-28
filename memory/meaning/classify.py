"""Fixed MiniLM encoder and small, portable linear classifiers."""
from pathlib import Path
import hashlib
import json
import math
import numpy as np

from phrases import OPS

REVISION='1110a243fdf4706b3f48f1d95db1a4f5529b4d41'
MODEL='sentence-transformers/all-MiniLM-L6-v2'
DIGEST={'model_quint8_avx2.onnx':'b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21',
        'tokenizer.json':'be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037'}


class Encoder:
    def __init__(self,folder):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        for f,h in DIGEST.items():
            if hashlib.sha256((folder/f).read_bytes()).hexdigest()!=h:
                raise ValueError('Unexpected encoder file '+f)
        opt=ort.SessionOptions()
        opt.intra_op_num_threads=1
        opt.inter_op_num_threads=1
        self.net=ort.InferenceSession(str(folder/'model_quint8_avx2.onnx'),sess_options=opt,
                                      providers=['CPUExecutionProvider'])
        self.tok=Tokenizer.from_file(str(folder/'tokenizer.json'))
        self.tok.no_truncation()
        self.tok.enable_padding()

    def encode(self,texts):
        enc=self.tok.encode_batch(texts)
        ids=np.asarray([e.ids for e in enc],np.int64)
        mask=np.asarray([e.attention_mask for e in enc],np.int64)
        a=self.net.run(None,dict(input_ids=ids,attention_mask=mask,token_type_ids=np.zeros_like(ids)))[0]
        mean=(a*mask[:,:,None]).sum(1)/mask.sum(1)[:,None]
        peaks=np.where(mask[:,:,None]>0,a,-np.inf).max(1)
        return np.concatenate([mean,peaks],axis=1)


def features(text):
    words=text.split()
    return set(words)|{a+' '+b for a,b in zip(words,words[1:])}


def sigmoid(x):
    return 1/(1+math.exp(-max(-80,min(float(x),80))))


class Classifier:
    def __init__(self,folder):
        self.encoder=Encoder(folder/'encoder')
        self.data=json.loads((folder/'weights.json').read_text())
        self.allowed={k:set(d['words']) for k,d in self.data.items()}
        self.context={k:np.asarray(d['coef']) for k,d in self.data.items()}

    def score(self,op,text,context):
        d=self.data[op]
        if context:
            return sigmoid(self.encoder.encode([text])[0]@self.context[op]+d['bias'])
        return sigmoid(d['intercept']+sum(d['terms'].get(w,0) for w in sorted(features(text))))
