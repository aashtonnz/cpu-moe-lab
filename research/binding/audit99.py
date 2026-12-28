"""Coverage and ordering diagnostics. This script alone uses public test descriptions."""
from collections import Counter
import json
import sys
from data99 import Path,read,triples
from learn99 import train,write,evidence,margin


def audit(folder):
    training=read(folder,'train')
    test=read(folder,'test')
    model=train(training)
    known={r['category'] for r in training}
    seen_edges={tuple(f) for r in training for f in triples(r)}
    seen_graphs={tuple(sorted(map(tuple,triples(r)))) for r in training}
    seen_pairs={tuple(sorted((p,q))) for k in model['order'] for p,q in [k.split('|')]}
    counts={k:Counter() for k in ('familiar','new')}
    # Post-hoc diagnostic prompted by the historical biography in the review.
    def tense(rows):
        subjects=set()
        cases=present=0
        for row in rows:
            fs=triples(row)
            dead={a for a,p,b in fs if p=='deathDate'}
            overlap={a for a,p,b in fs if p=='residence'}&dead
            if overlap:
                subjects.update(overlap)
                cases+=1
                _,steps=write(model,fs)
                present+=any(fs[i][0] in overlap and fs[i][1]=='residence' and frame=='@ lives in #'
                             for i,_,frame in steps)
        return dict(graphs=cases,distinct_subjects=len(subjects),present=present)

    for row in test:
        fs=triples(row)
        c=counts['familiar' if row['category'] in known else 'new']
        c['graphs']+=1
        c['train_graphs']+=tuple(sorted(map(tuple,fs))) in seen_graphs
        text,details=write(model,fs)
        c['literal_values']+=all(v.lower() in text.lower() for a,p,b in fs for v in (a,b))
        c['only_specialised']+=all(k=='learned' for i,k,_ in details)
        c['new_predicate_graphs']+=any(p not in model['seen'] for a,p,b in fs)
        for i,k,_ in details:
            a,p,b=fs[i]
            c['facts']+=1
            c['train_edges']+=(a,p,b) in seen_edges
            c['new_predicates']+=p not in model['seen']
            c['specialised']+=k=='learned'
        for p,q in evidence(row):
            c['orders']+=1
            vote=margin(model,p,q)
            if tuple(sorted((p,q))) in seen_pairs:
                c['observed']+=1
            if vote!=0:
                c['decided']+=1
                c['right']+=vote>0
    return dict(training=len(training),predicates=len(model['seen']),specialised=len(model['table']),
                general=model['common'],support=model['support'],order_pairs=len(seen_pairs),groups=counts,
                posthoc_tense=dict(train=tense(training),test=tense(test)))


if __name__=='__main__':
    print(json.dumps(audit(Path(sys.argv[1])),indent=2))
