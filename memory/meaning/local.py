"""Use learned word representations only for gaps in the approved vocabulary."""
import argparse
import json
import numpy as np
from pathlib import Path
from classify import Classifier
from phrases import generate, OPS
from interpret import warning,parse,require,decide,Clarify,predict
from trial import validate,summarize,grade
from time import perf_counter_ns
from statistics import median

LIMIT=.55
MODES=('guarded_context','warnings','known','permissive','neighbors')


def word_vectors(encoder,texts):
    enc=encoder.tok.encode_batch(texts)
    ids=np.asarray([e.ids for e in enc],np.int64)
    masks=np.asarray([e.attention_mask for e in enc],np.int64)
    features=encoder.net.run(None,dict(input_ids=ids,attention_mask=masks,token_type_ids=np.zeros_like(ids)))[0]
    for i,text in enumerate(texts):
        start=0
        for word in text.split():
            end=start+len(word)
            indices=[j for j,(a,b) in enumerate(enc[i].offsets) if b>start and a<end]
            if not indices:
                raise ValueError('Token alignment failed')
            vec=features[i,indices].mean(0)
            yield word,vec/max(np.linalg.norm(vec),1e-9)
            start=end+1


def build(folder,examples):
    model=Classifier(folder)
    pos={k:set(p) for k,p,n in generate()}
    neg={k:set(n) for k,p,n in generate()}
    for row in examples:
        rule_parts=row['rules'].strip().removesuffix('.').split('.')
        for i,part in enumerate(rule_parts+[row['question'].strip().removesuffix('?').removesuffix('.')]):
            try:
                c=parse(part.strip(),i==len(rule_parts))
            except Clarify:
                if row['variant']!='unsupported':
                    raise
                continue
            group=neg if row['variant']=='unsupported' else pos
            group[c['record'][0]].add(c['normalized'])
    data={}
    matrices={}
    for op in OPS:
        words=sorted(set(' '.join(pos[op]).split()))
        deny=sorted(set(' '.join(neg[op]).split())-set(words))
        data[op]=dict(words=words,deny=deny)
        # Limit repeated function words, retain varied contexts for each word.
        samples=sorted(pos[op])
        vectors={w:[] for w in words}
        for i in range(0,len(samples),16):
            for w,v in word_vectors(model.encoder,samples[i:i+16]):
                if len(vectors[w])<16:
                    vectors[w].append(v)
        bank=[(w,v) for w in words for v in vectors[w]]
        data[op]['labels']=[w for w,v in bank]
        matrices[op]=np.stack([v for w,v in bank])
        print(op,len(words),len(deny),len(bank),flush=True)
    (folder/'bank.json').write_text(json.dumps(data,indent=2)+'\n')
    np.savez_compressed(folder/'bank.npz',**matrices)


class Local:
    def __init__(self,folder):
        self.model=Classifier(folder)
        self.bank=json.loads((folder/'bank.json').read_text())
        with np.load(folder/'bank.npz',allow_pickle=False) as f:
            self.matrix=dict(f)

    def check(self,c,mode):
        op=c['record'][0]
        data=self.bank[op]
        reason=warning(c)
        if reason:
            return reason
        words=c['normalized'].split()
        veto=next((w for w in words if w in data['deny']),None)
        if veto:
            return 'Only seen in unsupported requests: '+veto
        unseen=set(words)-set(data['words'])
        if not unseen or mode=='permissive':
            return None
        if mode=='known':
            return 'Unfamiliar word: '+sorted(unseen)[0]
        c['neighbors']=[]
        for w,v in word_vectors(self.model.encoder,[c['normalized']]):
            if w in unseen:
                sims=self.matrix[op]@v
                j=int(sims.argmax())
                c['neighbors'].append(dict(word=w,closest=data['labels'][j],cosine=round(float(sims[j]),6)))
                if sims[j]<LIMIT:
                    return 'Insufficient match: '+w
        return None

    def run(self,rules,question,mode):
        if mode in ('guarded_context','warnings'):
            return predict(rules,question,self.model,mode)
        if mode not in MODES:
            raise ValueError(mode)
        parsed=[]
        try:
            require(0<len(rules)<=4096 and 0<len(question)<=512,'Text too long')
            clauses=rules.strip().removesuffix('.').split('.')
            require(len(clauses)<=32,'Too many instructions')
            for i,text in enumerate(clauses+[question.strip().removesuffix('?').removesuffix('.')]):
                c=parse(text.strip(),i==len(clauses))
                parsed.append(c)
                reason=self.check(c,mode)
                if reason:
                    raise Clarify(reason)
            events=[p['record'] for p in parsed[:-1]]
            query=parsed[-1]['record']
            return dict(events=events,query=query,parsed=parsed,**decide(events,query))
        except Clarify as exc:
            return dict(answer='CLARIFY',reason=str(exc),parsed=parsed)


def compare(data,folder,target):
    validate(data)
    target.mkdir(parents=True,exist_ok=False)
    model=Local(folder)
    summary={}
    for mode in MODES:
        rows=[]
        for row in data:
            args=row['rules'],row['question'],mode
            result=model.run(*args)
            times=[]
            for _ in range(7):
                start=perf_counter_ns()
                again=model.run(*args)
                times.append((perf_counter_ns()-start)/1000)
                if again!=result:
                    raise ValueError('Inconsistent prediction')
            rows.append(dict(**row,**grade(row,result),us=median(times),result=result))
        summary[mode]=summarize(rows)
        (target/(mode+'.json')).write_text(json.dumps(rows)+'\n')
        print(mode,summary[mode],flush=True)
    (target/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('source',type=Path)
    p.add_argument('--evaluate',type=Path)
    a=p.parse_args()
    data=json.loads(a.source.read_text())
    if a.evaluate:
        compare(data,a.folder,a.evaluate)
    else:
        build(a.folder,data)
