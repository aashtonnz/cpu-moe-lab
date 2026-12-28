"""Reproduce the authored DROP selection, counterfactuals and answer forms."""
from pathlib import Path
from collections import defaultdict
import json
import hashlib
import sys
import re

ROOT=Path(__file__).resolve().parent
REV='95cda593fae71b60b5b19f82de3fcf3298c1239c'
URL=f'https://huggingface.co/datasets/ucinlp/drop/resolve/{REV}/data/validation-00000-of-00001.parquet'
HASH='7f9a3bdbb1b5909abfa25cbab693f89f47568c98e6e03473500d604f044c8f68'
STEPS=['opening','number','original','changed','withheld']

# For every session replace the indicated original fragment to make two separate versions.
# The first three turns always use the unmodified document.
SPEC=[
 ('history_1125','Royal succession',[2,7,1],
  'Edward died in 1377, leaving the throne to his grandson, Richard II, then only ten years old.',
  'Edward died in 1377, leaving the throne to his grandson, Martin VI, then only ten years old.',
  'Edward died in 1377.', ['Martin VI'],{0:['6 months']}),
 ('history_487','Services in Paraguay',[8,2,10],
  'Instability in the economy and a large black market have hampered',
  'Unreliable transport and a large black market have hampered',
  'A large black market has hampered',['Unreliable transport'],{2:['economic instability']}),
 ('history_671','Family history',[0,1,21],
  'Catherine, fourth daughter of Sir Anthony Cooke.', 'Catherine, fourth daughter of Sir Edmund Vale.',
  'Catherine.',['Sir Edmund Vale','Edmund Vale'],{2:['Anthony Cooke']}),
 ('history_1423','Border history',[11,2,6],
  'King Bayinnaung of the Toungoo dynasty conquered', 'King Narin of the Toungoo dynasty conquered',
  'the Toungoo dynasty conquered',['King Narin','Narin'],{2:['Bayinnaung']}),
 ('history_883','Union membership',[8,1,14],
  ', chiefly in underground mines in Kentucky and West Virginia.',', chiefly in surface mines in Kentucky and West Virginia.',
  '.',['surface mines'],{}),
 ('nfl_1486','Opening score',[11,5,1],
  'as rookie kicker Ryan Succop got', 'as rookie kicker Noah Carter got','on',
  ['Noah Carter','Carter','rookie kicker Noah Carter'],{0:['fourth quarter','4th','4th quarter','4'],2:['Succop','rookie kicker Ryan Succop']}),
 ('nfl_1672','Touchdown distance',[0,2,3],
  'a 34-yard touchdown pass','a 27-yard touchdown pass','a touchdown pass',['27','27 yards','27-yard'],
  {0:['16 yards','16-yard'],1:['zero','none','scoreless'],2:['34 yards','34-yard']}),
 ('nfl_3387','Rushing statistics',[0,3,1],
  'He carried 24 times for career-high 129 yards.', 'He carried 19 times for career-high 129 yards.',
  'He ran for career-high 129 yards.', ['19','19 times','19 carries'],{0:['New England Patriots'],2:['24 times','24 carries']})
]


def build(path):
    import duckdb
    assert hashlib.sha256(path.read_bytes()).hexdigest()==HASH
    db=duckdb.connect(config={'threads':1})
    docs=defaultdict(list)
    for k,i,p,q,a in db.read_parquet(str(path)).fetchall():
        if len(set(a['spans']))==1:
            docs[k].append((p,q,a['spans'][0],i))
    out=[]
    for k,title,ids,old,new,removed,alt,aliases in SPEC:
        sample=[docs[k][i] for i in ids]
        text=sample[0][0]
        assert all(r[0]==text for r in sample) and text.count(old)==1
        versions=[text]*3+[text.replace(old,new),text.replace(old,removed)]
        turns=[]
        for j,(version,step) in enumerate(zip(versions,STEPS)):
            _,q,gold,identifier=sample[min(j,2)]
            forms=[gold,*aliases.get(j,[])] if j<3 else alt if j==3 else ['UNKNOWN']
            turns.append(dict(step=step,question=q,answers=forms,source_id=identifier,doc=version))
        assert turns[2]['answers'][0] in old and alt[0] in new
        out.append(dict(title=title,section=k,turns=turns))
    return out


def normal(text):
    s=re.sub(r'(?<=\d),(?=\d{3}\b)','',text.strip().casefold())
    s=re.sub(r'\b(a|an|the)\b',' ',s)
    s=re.sub(r'[^\w.\-]+',' ',s).strip(' .')
    return ' '.join(s.split())


def sessions():
    return json.loads((ROOT/'cases.json').read_text())


if __name__=='__main__':
    src=Path(sys.argv[1])
    if not src.exists():
        import urllib.request
        urllib.request.urlretrieve(URL,src)
    print(json.dumps(build(src),ensure_ascii=False,indent=1))
