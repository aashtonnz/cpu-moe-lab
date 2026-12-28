"""Build five independent requests per document. Only the document and question reach the models."""
import json
import sys
from pathlib import Path
from trainset import nums,execute,OPS,LIMIT
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'evidence'))
from data102 import HASH,normal
STEPS=['lookup','original','changed','unrelated','missing']

# Section, title, lookup, arithmetic prompt, operation, fixed operand, edited operand,
# new value, distractor edit, and withdrawal. Integer questions index single-label rows.
PUBLIC=[
 ('history_1498','Art galleries',8,1,'gap',1973,2012,'2016',('2007','2005'),
  ('Gallery founded in 2012,','Gallery,')),
 ('history_539','Engagements in Lahti',2,7,'sum',80,600,'550',('30,000','28,000'),
  ('600 Reds','an unreported number of Reds')),
 ('history_325','Career in France',6,4,'gap',1783,1765,'1769',('1787','1789'),
  ('Artois in 1765.','Artois.')),
 ('history_424','Birth rates',('When did death registration start?','1990'),1,'gap',32,13,'15',('1990','1993'),
  ('from 32 to 13 per 1,000','from 32 per 1,000 to an undisclosed rate')),
 ('nfl_610','Chicago game',0,3,'sum',7,35,'31',('158','163'),
  ('a 35-7 victory over the Packers','a victory over the Packers, who scored 7 points')),
 ('history_460','Church history',0,3,'gap',1642,1640,'1636',('5,000','5,400'),
  ('Batavia in 1640.','Batavia.'))
]
FICTION=[
 ('Clinic visits','The Willow clinic recorded 26 walk-in visits and 42 booked visits on Tuesday. On Wednesday it recorded 19 walk-ins and 37 booked visits. The Thursday shift was cancelled due to a power cut.',
  ('Which shift was cancelled?','Thursday','Thursday shift'), 'How many visits did Willow record in total on Wednesday?',
  'sum',37,19,'23',('42','45'),('19 walk-ins','an unspecified number of walk-ins')),
 ('Warehouse returns','Pine returned 58 crates to the warehouse by Friday. Cedar sent back 34 crates and Birch returned 17. The following Monday the warehouse sent 25 empty crates to Cedar.',
  ('How many crates did Birch return?','17','17 crates'),'How many more crates did Pine return than Cedar?',
  'gap',58,34,'28',('17','21'),('Cedar sent back 34 crates and Birch','Cedar also sent some crates back. Birch')),
 ('Festival bookings','The ferry company sold 73 tickets to visitors and 18 to staff on Friday. On Saturday, 66 visitors and 21 staff bought tickets. A separate boat carried 14 musicians for free. The organisers used the river pier.',
  ('Which pier did the organisers use?','river pier','river'),'Across both days, how many tickets did staff buy altogether?',
  'sum',18,21,'32',('73','64'),('66 visitors and 21 staff','66 visitors and some staff')),
 ('Repair estimates','The first quote for roof repairs was $860 and included materials. The second firm quoted $715 including materials. Both firms charge $45 for a site visit. Mira hired the second firm and set aside $120 for paint.',
  ('Who hired the second firm?','Mira'),'How much less was the second roof repair quote than the first, in dollars?',
  'gap',715,860,'945',('120','130'),('was $860 and included','included'))
]


def build(path):
    import hashlib,duckdb
    from collections import defaultdict
    assert hashlib.sha256(path.read_bytes()).hexdigest()==HASH
    d=defaultdict(list)
    db=duckdb.connect(config={'threads':1})
    for key,uid,p,q,a in db.read_parquet(str(path)).fetchall():
        if len(set(a['spans']))==1:
            d[key].append((uid,p,q,a['spans'][0]))
    docs=[]
    for i,(key,title,look,num,op,x,y,new,edit,gone) in enumerate(PUBLIC+[(f'lab_{i}',title,*args)
            for i,(title,p,*args) in enumerate(FICTION)]):
        ids=[]
        if key in d:
            uid,p,q,g=d[key][num]
            ids.append(uid)
            assert str(execute(x,y)[OPS.index(op)])==g
            if isinstance(look,int):
                uid2,p2,q2,g2=d[key][look]
                assert p2==p
                ids.append(uid2)
                look=(q2,g2)
        else:
            p=FICTION[i-len(PUBLIC)][1]
            q=num
        assert look[1] in p and p.count(str(y))==p.count(edit[0])==p.count(gone[0])==1
        versions=[p,p,p.replace(str(y),new),p.replace(*edit),p.replace(*gone)]
        turns=[]
        for j,doc in enumerate(versions):
            ns=[z[2] for z in nums(doc)]
            assert 2<=len(ns)<=LIMIT
            args=[]
            if j==0:
                answers=list(look[1:])
            elif j==4:
                assert x in ns and y not in ns
                answers=['UNKNOWN']
            else:
                args=[x,int(new) if j==2 else y]
                assert all(ns.count(v)==1 for v in args)
                answers=[str(execute(*args)[OPS.index(op)])]
            turns.append(dict(step=STEPS[j],doc=doc,q=look[0] if j==0 else q,answers=answers,
                              operation=op if args else 'copy' if j==0 else 'missing',values=args))
        docs.append(dict(title=title,section=key,ids=ids,turns=turns))
    return docs


def cases():
    return json.loads((ROOT/'cases.json').read_text())


if __name__=='__main__':
    print(json.dumps(build(Path(sys.argv[1])),ensure_ascii=False,indent=1))
