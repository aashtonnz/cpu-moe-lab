"""Hand-authored changes and a reproducible, disjoint public passage screen."""
import hashlib,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT.parent/'quantities'),str(ROOT.parent/'evidence')]
from trainset import nums,matches,execute,OPS
from data102 import HASH,normal

STEPS=['original','question','swap','distraction','withdrawal','lookup']
# First two values are requested together. Swap the first and third. Edit the fourth independently.
WORK=[
 ('Parcel team',
  'On Monday, Lena shipped 42 parcels. Omar shipped 23 parcels on Monday. Jules shipped 36 parcels on Monday. Lena shipped 18 parcels on Tuesday. The supervisor was Rae.',
  (42,23,36,18,50),
  ('How many more parcels did Lena ship than Omar on Monday?','gap'),
  ('How many parcels did Jules and Omar ship in total on Monday?','sum',36,23),
  'Omar shipped 23 parcels on Monday. ',('Who was the supervisor?','Rae')),
 ('Student attendance',
  'West Hall had 64 students and 12 teachers at the morning briefing. At the afternoon session West Hall welcomed 51 students and 17 teachers. The coordinator was Helen Park.',
  (64,51,12,17,19),
  ('How many students attended the morning and afternoon sessions combined, counting each attendance?','sum'),
  ('How many more teachers came in the afternoon than in the morning?','gap',17,12),
  '51 students and ',('Who coordinated the briefings?','Helen Park')),
 ('Dry goods',
  'The cafe bought 16 kg of flour from Grove and 24 kg of flour from Hill. It ordered 32 kg of rice from Grove. Hill delivered 13 kg of rice. The invoice went to Paula.',
  (16,24,32,13,15),
  ('How many kg of flour did Grove and Hill supply altogether?','sum'),
  ('What was the difference between the kg of rice from Grove and Hill?','gap',32,13),
  ' and 24 kg of flour from Hill',('Who received the invoice?','Paula')),
 ('Two grants',
  'In April the garden fund received $740 from Northside. Southbank contributed $510 to the garden fund in April. Northside provided $620 in May. A separate school fund got $240 from Southbank in April. Dario signed the receipt.',
  (740,510,620,240,295),
  ('How much more did Northside give the garden fund in April than Southbank, in dollars?','gap'),
  ('What was the total from Northside in April and May, in dollars?','sum',740,620),
  'Southbank contributed $510 to the garden fund in April. ',('Who signed the receipt?','Dario')),
 ('Port traffic',
  'At dawn, vessels unloaded 48 pallets at Pier A and 31 pallets at Pier B. The Port Authority logged 37 pallets at Pier C. At dusk Pier B took delivery of 26 pallets. The shift report was written by Jun.',
  (48,31,37,26,29),
  ('What is the difference in pallets unloaded at Pier A versus Pier B at dawn?','gap'),
  ('How many pallets arrived at Pier B in total across dawn and dusk?','sum',31,26),
  ' and 31 pallets at Pier B',('Who wrote the shift report?','Jun')),
 ('Volunteer rota',
  'Sam covered 11 hours on Saturday. On Sunday Sam worked 14 hours. Mina worked 8 hours on Saturday. Mina covered 7 hours on Sunday. The rota was approved by Arturo.',
  (11,14,8,7,6),
  ('How many hours did Sam work in total on Saturday and Sunday?','sum'),
  ('How many more hours did Sam work than Mina on Saturday?','gap',11,8),
  'On Sunday Sam worked 14 hours. ',('Who approved the rota?','Arturo')),
 ('Service desk',
  'Of the requests closed on Friday, 91 were handled by the east desk, 57 by the west desk and 75 by the central desk. On Thursday the west desk had closed 43 requests. The team met in Milton.',
  (91,57,75,43,46),
  ('How many more requests did the east desk close on Friday than the west desk?','gap'),
  ('How many requests did the west desk close altogether on Thursday and Friday?','sum',43,57),
  ', 57 by the west desk',('Where did the team meet?','Milton')),
 ('Tree nursery',
  'At the start of June, Willow nursery sold 27 oak saplings. It also sold 38 birch saplings that month. Elm nursery sold 46 oak saplings in June and sold 22 birch saplings. The driver was Beth.',
  (27,38,46,22,30),
  ('What was the combined number of oak and birch saplings sold by Willow in June?','sum'),
  ('How many more oak saplings did Elm sell than Willow in June?','gap',46,27),
  'It also sold 38 birch saplings that month. ',('Who drove the delivery?','Beth'))
]


def authored():
    out=[]
    for title,doc,(a,b,c,d,z),(q,op),(other,op2,x,y),delete,lookup in WORK:
        assert len({a,b,c,d,z})==5 and all(doc.count(str(v))==1 for v in (a,b,c,d))
        assert doc.count(delete)==1 and str(b) in delete
        versions=[doc,doc,doc.replace(str(a),'@').replace(str(c),str(a)).replace('@',str(c)),
                  doc.replace(str(d),str(z)),doc.replace(delete,''),doc]
        turns=[]
        for j,s in enumerate(versions):
            values=[[a,b],[x,y],[c,b],[a,b],[],[]][j]
            method=op2 if j==1 else op if j<4 else 'missing' if j==4 else 'copy'
            if values:
                assert all([v[2] for v in nums(s)].count(n)==1 for n in values)
                gold=str(execute(*values)[OPS.index(method)])
            else:
                gold=lookup[1] if j==5 else 'UNKNOWN'
            turns.append(dict(step=STEPS[j],q=other if j==1 else lookup[0] if j==5 else q,
                              doc=s,op=method,values=values,gold=gold))
        assert turns[0]['gold'] not in [turns[i]['gold'] for i in (1,2)]
        out.append(dict(title=title,turns=turns))
    return out


def exclude():
    prior=ROOT.parent/'quantities/recorded'
    seen={t[2] for t in json.loads((prior/'ids.json').read_text())}
    for f in ('quantities','evidence'):
        seen.update(x['section'] for x in json.loads((ROOT.parent/f/'cases.json').read_text()))
    for f in ('transfer','switch'):
        seen.update(json.loads(r)['section'] for r in (prior/(f+'.jsonl')).read_text().splitlines())
    return seen


def public(src,base):
    import duckdb
    from tokenizers import BertWordPieceTokenizer
    assert hashlib.sha256(src.read_bytes()).hexdigest()==HASH
    tok=BertWordPieceTokenizer(str(base/'vocab.txt'),lowercase=True)
    db=duckdb.connect(config={'threads':1})
    seen=exclude()
    allrows=db.read_parquet(str(src)).fetchall()
    used={' '.join(p.casefold().split()) for s,uid,p,q,a in allrows if s in seen}
    rows=[]
    for s,uid,p,q,a in allrows:
        if s in seen or len(set(a['spans']))!=1 or len(p.split())>240 or ' '.join(p.casefold().split()) in used:
            continue
        ns=nums(p)
        g=a['spans'][0]
        if not 3<=len(ns)<=16 or not g.isdigit() or int(g) in [v[2] for v in ns]:
            continue
        ms=matches(ns,int(g))
        if len(ms)!=1 or len(tok.encode(q,p).ids)>512:
            continue
        if not re.search(r'\b(more|fewer|less|longer|shorter|combined|difference|total|altogether|sum|together)\b',q,re.I):
            continue
        i,j,k=ms[0]
        rows.append(dict(step='public',section=s,uid=uid,doc=p,q=q,op=OPS[k],gold=g,values=[ns[i][2],ns[j][2]]))
    rows.sort(key=lambda r:hashlib.sha256(r['uid'].encode()).hexdigest())
    picked=set()
    for r in rows:
        r['direct']=len(picked)<6 and r['section'] not in picked
        if r['direct']:
            picked.add(r['section'])
    return [dict(title=r['section'],turns=[r]) for r in rows]


def cases():
    return json.loads((ROOT/'cases.json').read_text())


if __name__=='__main__':
    print(json.dumps(authored()+public(*map(Path,sys.argv[1:])),ensure_ascii=False,indent=1))
