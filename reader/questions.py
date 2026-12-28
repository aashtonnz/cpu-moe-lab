"""Reproducible passage selection and CPU retrieval, with no reference answer inputs."""
import argparse
import hashlib
import json
import math
import random
import re
import time
import urllib.request
from collections import Counter
from pathlib import Path

HASH={'dev':'95aa6a52d5d6a735563366753ca50492a658031da74f301ac5238b03966972c9',
      'train':'3527663986b8295af4f7fcdff1ba1ff3f72d07d61a20f487cb238a6ef92fd955'}
STOP=set('the a an by at for from on in and when what where who how why which whom that was were is of to do did does has had are be it its as with or into this'.split())
WORD=re.compile(r"\w+",re.UNICODE)
BREAK=re.compile(r'(?<=[.!?])\s+(?=[A-Z0-9“"‘(])')


def source(folder,kind):
    folder.mkdir(exist_ok=True,parents=True)
    path=folder/(kind+'.json')
    raw=path.read_bytes() if path.exists() else urllib.request.urlopen(
        f'https://rajpurkar.github.io/SQuAD-explorer/dataset/{kind}-v1.1.json',timeout=180).read()
    if hashlib.sha256(raw).hexdigest()!=HASH[kind]:
        raise ValueError('Unexpected dataset hash')
    if not path.exists(): path.write_bytes(raw)
    return json.loads(raw)['data']


def select(articles):
    rng=random.Random(96061)
    rows=[]
    for article in articles:
        for p in rng.sample(article['paragraphs'],2):
            q=rng.choice(p['qas'])
            rows.append(dict(id=q['id'],topic=article['title'],text=p['context'],q=q['question'],
                             refs=[a['text'] for a in q['answers']],starts=[a['answer_start'] for a in q['answers']],group='natural'))
    rng.shuffle(rows)
    return rows


def probes():
    rows=[]
    for i,(obj,attribute,a,b,decoy) in enumerate([
        ('Birch ferry','departure pier','Amber','Silver','Red'),
        ('Kite observatory','opening month','May','June','March'),
        ('Jade concert','venue','Astor Hall','Maple Hall','Town Hall'),
        ('Fennel order','box count','18','52','24'),
        ('Northwind train','departure time','09:15','11:45','06:30'),
        ('Raven parcel','recipient','Mira','Ellis','Sam'),
        ('Olive archive','shelf code','K17','P83','X12'),
        ('Orchid team','meeting day','Tuesday','Friday','Sunday')]):
        for j,value in enumerate([a,b,None]):
            fact=(f'The {attribute} for the {obj} is {value}.' if value else
                  f'The {obj} has a confirmed booking.')
            text=f'The {attribute} for a different booking is {decoy}. {fact} An audit is planned next week.'
            rows.append(dict(id=f'probe{i}_{j}',topic=obj,text=text,q=f'What is the {attribute} for the {obj}?',
                             refs=[value or 'UNKNOWN'],group='missing' if j==2 else 'changed'))
    return rows


def sentences(text):
    starts=[0]+[m.end() for m in BREAK.finditer(text)]
    return [(a,text[a:b].rstrip()) for a,b in zip(starts,starts[1:]+[len(text)])]


def terms(text):
    return [w for w in WORD.findall(text.lower()) if w not in STOP]


def rank(text,q):
    chunks=sentences(text)
    words=[terms(s) for _,s in chunks]
    df=Counter(w for ws in words for w in set(ws))
    qw=terms(q)
    pairs=set(zip(qw,qw[1:]))
    scores=[]
    for ws in words:
        counts=Counter(ws)
        overlap=sum(math.log(1+(len(words)-df[w]+.5)/(df[w]+.5))*counts[w]*2.2/
                    (counts[w]+.6+.6*len(ws)/18) for w in set(qw) if counts[w])
        scores.append(overlap+.6*len(pairs.intersection(zip(ws,ws[1:]))))
    return chunks,sorted(range(len(chunks)),key=lambda i:-scores[i]),scores


def retrieve(text,q):
    chunks,order,_=rank(text,q)
    idx=sorted(order[:2])
    return ' '.join(chunks[i][1] for i in idx),idx


def prompt(text,q):
    return ('<|im_start|>user\nAnswer the question using the passage. Copy just the shortest exact answer '
            'from the passage. If the passage does not say, output UNKNOWN.\n\nPassage:\n'+text+
            '\n\nQuestion: '+q+'<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n')


def prepare(folder):
    rows=select(source(folder,'dev'))+probes()
    with (folder/'prompts.bin').open('wb') as f:
        def add(key,p):
            data=p.encode()
            f.write(f'{key} {len(data)}\n'.encode()+data)
        add('warmup',prompt('The laboratory opened in Brighton in 2007.','Where did it open?'))
        for i,r in enumerate(rows):
            start=time.process_time_ns()
            short,idx=retrieve(r['text'],r['q'])
            r['retrieval_ms']=(time.process_time_ns()-start)/1e6
            r.update(short=short,idx=idx)
            for m in (('full','short') if i%2==0 else ('short','full')):
                add(f'{i}_{m}',prompt(r['text'] if m=='full' else short,r['q']))
    (folder/'questions.json').write_text(json.dumps(rows,indent=2)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    prepare(p.parse_args().folder)
