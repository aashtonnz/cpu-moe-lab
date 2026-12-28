"""Fresh development pairs. The assistant receives only the text."""
import csv
import json
from pathlib import Path
from cases import dataset
from work import build,BENCH,digest


def item(text,answer,source='local',op=None):
    return dict(text=text,answers=answer if isinstance(answer,list) else [str(answer)],source=source,op=op)


def passages(src,t87,t88):
    used={digest(x['turns'][0].split('\n\n')[1]) for x in t87 if x['group']=='reading'}
    used.update(digest(x['text'].split('\n\n')[0]) for x in t88 if x['group']=='reading')
    used.update(r['text_sha256'] for r in csv.DictReader((BENCH/'public.csv').read_text().splitlines()))
    used.update((BENCH/'prior_context_hashes.txt').read_text().splitlines())
    choices=[]
    for a in json.loads((src/'squad').read_text())['data']:
        for p in a['paragraphs']:
            t=p['context']
            if digest(t) in used or len(t)>680:
                continue
            yes=[q for q in p['qas'] if q['answers'] and max(len(ans['text']) for ans in q['answers'])<=30]
            no=[q for q in p['qas'] if q['is_impossible']]
            if yes and no:
                choices.append((digest('study89'+t),a['title'],t,yes[0],no[0]))
    seen=set()
    for _,title,t,y,n in sorted(choices):
        if title in seen:
            continue
        seen.add(title)
        if len(seen) in (4,5,6,7,8,10,11,12):
            yield [item(t+'\n\n'+q['question'],sorted({v['text'] for v in q['answers']}) or ['UNKNOWN'],q['id']) for q in (y,n)]
        if len(seen)==12:
            return


def maths(src,t87,t88):
    blocked={r['source_id'] for r in csv.DictReader((BENCH/'public.csv').read_text().splitlines())}
    blocked.update(x['key'] for x in t87 if x['group']=='math')
    blocked.update(r['source'][3:] for r in t88 if r['source'].startswith('gsm'))
    data=list(map(json.loads,(src/'gsm').read_text().splitlines()))
    for i,old,new,value in [(486,'12','16',8),(978,'40%','25%',175),(1143,'6','9',450),
        (1149,'3','5',155),(33,'110','140',85),(83,'25','30',720),
        (704,'$10 on','$15 on',45),(908,'30','40',22)]:
        t=data[i]['question']
        assert t.count(old)==1 and str(i) not in blocked
        yield [item(t,data[i]['answer'].split('#### ')[-1].strip(),'gsm'+str(i)),
               item(t.replace(old,new),value,'edit'+str(i))]


def notices():
    for template,a,b,x,y in [
        ('The flyer says the ferry leaves from Nelson. The operator has since {}. Where does the ferry now leave from?',
         'moved departures to Picton','moved departures to Havelock','Picton','Havelock'),
        ('Blue is the usual queue for new claims. For Monday only, send them to Amber. Which queue handles new claims on {}?',
         'Monday','Tuesday','Amber','Blue'),
        ('Rosa covered for Kiri while she was away. {} Who is in charge now?',
         'Kiri returned and resumed the role.','Kiri extended her leave and Rosa stayed in charge.','Kiri','Rosa'),
        ('A note in the draft reads “Meet in Alder”. The signed copy names {} as the room. Which room was approved?',
         'Willow','Birch','Willow','Birch'),
        ('The application was filed in April. {} In which month was it approved?',
         'Approval came in June.','A review began in June.','June','UNKNOWN'),
        ('The depot shipped 18 crates. The log records 16 crates {}. How many crates reached the shop?',
         'delivered to the shop','loaded onto the van','16','UNKNOWN'),
        ('Noah requested a desk near the window. Desk 27 was {}. Which desk was assigned to Noah?',
         'assigned to Noah','vacant during his visit','27','UNKNOWN'),
        ('The quote was $480. The customer {} $420. How many dollars did the customer pay?',
         'paid','offered','420','UNKNOWN')]:
        yield [item(template.format(a),x),item(template.format(b),y)]


def operation_pairs():
    # Three distinct answers per list. The requested operation changes but the data stay fixed.
    for numbers,left,right in [
        ([1,1,4,8,11],('mean',5),('median',4)),
        ([2,2,6,12,13],('mode',2),('mean',7)),
        ([3,3,7,8,19],('median',7),('mode',3)),
        ([4,4,9,10,23],('mean',10),('mode',4))]:
        yield [item(f'In Python, what is the {fn} of {numbers}?',value,f'list-{fn}',fn+'('+str(numbers)+')')
               for fn,value in (left,right)]
    for name,start,times,answers in [
        ('Briar','09:15',['09:44','09:45'],['BUSY','FREE']),
        ('Beach','15:30',['15:00','15:01'],['FREE','BUSY'])]:
        yield [item(f'Book {name} today at {start}. Is {t} today free?',v,'schedule',
                    [[['set',name.lower(),'today',start]],['free','today',t]]) for t,v in zip(times,answers)]
    for name,t,u in [('Lake','12:50','14:10'),('Moss','08:00','10:25')]:
        yield [item(f'Book {name} today at {t}. Move {name} to tomorrow at {u}. When does {name} start {d}?',
                    v,'schedule',[[['set',name.lower(),'today',t],['set',name.lower(),'tomorrow',u]],
                    ['when',name.lower(),d]]) for d,v in [('today','UNKNOWN'),('tomorrow',u)]]
    for expr,value,changed,target in [
        ('mean([6, 10])','8','What does mean([6, 10]) - 3 return in Python?','5'),
        ('median([4, 9, 12])','9','What does median([4, 9, 12]) > 10 return in Python?','False'),
        ('mode([5, 7, 7])','7','What type does mode([5, 7, 7]) return in Python?','int'),
        ('mean([8, 12])','10','What does mean([8, 12]) return in Python if each value is halved first?','5')]:
        yield [item(f'What does {expr} return in Python?',value,'single',expr),item(changed,target,'scope')]


def make(src):
    t87=sum(build(src),[])
    t88=dataset(src)
    rows=[]
    for g,pairs,n in [('passage',passages(src,t87,t88),8),('notice',notices(),8),
                      ('math',maths(src,t87,t88),8),('operation',operation_pairs(),12)]:
        pairs=list(pairs)
        assert len(pairs)==n
        for i,(x,y) in enumerate(pairs,1):
            assert set(x['answers']).isdisjoint(y['answers'])
            rows.extend(dict(z,group=g,pair=g+str(i)) for z in (x,y))
    assert len({x['text'] for x in rows})==72
    assert not {x['text'] for x in rows}.intersection(x['text'] for x in t88)
    return rows
