"""Training from final answers. Only the training split is used in this module."""
import hashlib
import itertools
import random
import re
from pathlib import Path

SHA='abb5e578c2156a61f83b56c066a922ec1c7c5140638a3f0f2a7c348fafe1cb35'
NUM=re.compile(r'(?<!\w)(?:\d{1,3}(?:,\d{3})+|\d+)\b')
CUE=re.compile(r'\b(more|fewer|less|longer|shorter|difference|combined|total|sum|years|altogether|between|before|after|together|in all|both|win by|lose by|margin|lost|gain|apart|last|increase|decrease|change)\b',re.I)
LIMIT=16
PAIRS=list(itertools.combinations(range(LIMIT),2))
OPS=('gap','sum')
SEED=10301


def nums(doc):
    return [(m.start(),m.end(),int(m[0].replace(',',''))) for m in NUM.finditer(doc)
            if not re.search(r'\d\.$',doc[:m.start()]) and not re.match(r'\.\d',doc[m.end():])]


def execute(a,b):
    return (abs(a-b),a+b)


def matches(ns,g):
    return [(i,j,k) for i,j in PAIRS if j<len(ns)
            for k,y in enumerate(execute(ns[i][2],ns[j][2])) if y==g]


def extract(path):
    import duckdb
    assert hashlib.sha256(path.read_bytes()).hexdigest()==SHA
    pools={k:[] for k in ['gap','sum','text','number']}
    db=duckdb.connect(config={'threads':1})
    for section,uid,doc,q,a in db.read_parquet(str(path)).fetchall():
        if len(doc.split())>145 or len(q.split())>34 or len(set(a['spans']))!=1:
            continue
        g=a['spans'][0]
        ns=nums(doc)
        if not 3<=len(ns)<=LIMIT:
            continue
        if g.isdigit() and int(g) not in [x[2] for x in ns] and CUE.search(q):
            solutions=matches(ns,int(g))
            if not solutions or len(solutions)>5 or len({x[2] for x in solutions})>1:
                continue
            key=OPS[solutions[0][2]]
        elif g in doc and g.strip() and len(g.split())<=7 and doc.count(g)==1:
            key='number' if g.isdigit() else 'text'
        else:
            continue
        pools[key].append(dict(uid=uid,section=section,doc=doc,q=q,gold=g,kind=key))
    rng=random.Random(SEED)
    rows=[]
    for key,n in [('gap',760),('sum',225),('number',260),('text',340)]:
        rng.shuffle(pools[key])
        rows.extend(pools[key][:n])
    unique=[r for r in rows if r['kind'] in OPS and len(matches(nums(r['doc']),int(r['gold'])))==1]
    rng.shuffle(unique)
    for r in unique[:320]:
        ns=nums(r['doc'])
        i,j,k=matches(ns,int(r['gold']))[0]
        a,b,_=ns[rng.choice([i,j])]
        doc=r['doc'][:a]+rng.choice(['an unspecified number','an unknown amount','[redacted]','?'])+r['doc'][b:]
        rows.append(dict(r,doc=doc,kind='missing',gold='UNKNOWN'))
    return rows


if __name__=='__main__':
    import sys,collections
    rows=extract(Path(sys.argv[1]))
    print(collections.Counter(r['kind'] for r in rows),len({r['section'] for r in rows}))
