"""GEM WebNLG+ English, plus paired authored changes. Test descriptions never enter training."""
import copy
import hashlib
import json
from pathlib import Path
import random
import re
import sys
import urllib.request

ROOT=Path(__file__).parent
URL='https://storage.googleapis.com/huggingface-nlp/datasets/gem/gem_web_nlg/webnlg_en_{}.json'
DIGEST={'train':'959646a986465c436362dfc44bb4966d5a2d39f2725b39fe32701981daf666d0',
        'test':'68a4a919a9b805e17959a52f7d5c14a6083bba1459645b4189824fca468e362d'}


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def read(folder,part):
    p=folder/(part+'.json')
    assert sha(p)==DIGEST[part]
    return json.loads(p.read_text())['values']


def triples(row):
    return [[a.replace('_',' ').strip('"'),p,b.replace('_',' ').strip('"')]
            for a,p,b in (s.split(' | ') for s in row['input'])]


def cases(folder):
    rows=[]
    for name,group,base,edits in json.loads((ROOT/'edits.json').read_text()):
        alt=copy.deepcopy(base)
        for i,j,value in edits:
            alt[i][j]=value
        for version,facts in [('A',base),('B',alt)]:
            rows.append(dict(name=name+' '+version,group=group,facts=facts))
    test=read(folder,'test')
    rng=random.Random(9901)
    for topic in ('Film','Scientist','MusicalWork'):
        for length in (2,3):
            pool=[r for r in test if r['category']==topic and len(r['input'])==length
                  and len({(a,p) for a,p,b in triples(r)})==length
                  and all(len(s)<=45 and not re.search(r'[<>\n]',s) for t in triples(r) for s in t)]
            for r in rng.sample(pool,2):
                rows.append(dict(name=topic+' '+str(r['id']),group='public',
                                 source=r['webnlg-id'],facts=triples(r)))
    return rows


if __name__=='__main__':
    folder=Path(sys.argv[1])
    folder.mkdir(exist_ok=True,parents=True)
    for part in DIGEST:
        p=folder/(part+'.json')
        if not p.exists():
            urllib.request.urlretrieve(URL.format(part),p)
        print(part,len(read(folder,part)))
