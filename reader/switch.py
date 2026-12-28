"""Follow-up diagnostic. Keep the passage constant while changing the requested item."""
import argparse
import json
from pathlib import Path
from questions import prompt,probes
from metrics import measure


def cases():
    variants=probes()
    out=[]
    for i,(kind,other,third) in enumerate([
        ('departure pier','Rowan','Ash'),('opening month','Dune','Star'),
        ('venue','Pine','Lime'),('box count','Parsley','Dill'),
        ('departure time','Eastwind','Westwind'),('recipient','Hawk','Finch'),
        ('shelf code','Cedar','Cypress'),('meeting day','Iris','Lily')]):
        original=variants[3*i]['topic']
        noun=original.split()[-1]
        names=[original,f'{other} {noun}',f'{third} {noun}']
        refs=[variants[3*i+j]['refs'][0] for j in range(3)]
        clauses=[f'The {kind} for the {names[j]} is {refs[j]}.' for j in (0,1)]
        if i%2:clauses.reverse()
        passage=' '.join(clauses)
        for name,target in zip(names,refs):
            out.append(dict(text=passage,q=f'What is the {kind} for the {name}?',target=target))
    return out


def write(folder):
    with (folder/'switch.bin').open('wb') as f:
        for i,r in enumerate(cases()):
            b=prompt(r['text'],r['q']).encode()
            f.write(f'switch{i} {len(b)}\n'.encode()+b)


def score_switch(folder):
    from extractor import answer,read_model
    model=read_model(folder/'extractor.json')
    lines=(folder/'switch.tsv').read_text().splitlines()
    results=[]
    for i,(line,r) in enumerate(zip(lines,cases(),strict=True)):
        key,n,g,stop,cpu,pre,wall,raw,ids=line.split('\t')
        if key!=f'switch{i}' or int(g)!=len([x for x in ids.split(',') if x]):
            raise ValueError('Bad generation')
        r['full']=bytes.fromhex(raw).decode(errors='replace').strip()
        r['direct']=answer(model,r['text'],r['q'])[0]
        results.append(r)
    for m in ('full','direct'):
        hits=[measure(r[m],[r['target']])[0] for r in results]
        print(m,'strict known',sum(r[m]==r['target'] for r in results if r['target']!='UNKNOWN'))
        print(m,'known',sum(hits[::3])+sum(hits[1::3]),'both',sum(hits[i] and hits[i+1] for i in range(0,24,3)),
              'missing',sum(r[m]=='UNKNOWN' for r in results[2::3]))
    (folder/'switch.json').write_text(json.dumps(results,indent=2)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('--score',action='store_true')
    args=p.parse_args()
    (score_switch if args.score else write)(args.folder)
