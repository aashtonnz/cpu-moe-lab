"""Paired development cases. Only the text field goes to the automatic systems."""
import csv
import json
import re
from pathlib import Path
from work import BENCH,ROOT,build,digest


def reading(src,prior):
    used={digest(x['turns'][0].split('\n\n')[1]) for x in prior if x['group']=='reading'}
    used.update(r['text_sha256'] for r in csv.DictReader((BENCH/'public.csv').read_text().splitlines()))
    used.update((BENCH/'prior_context_hashes.txt').read_text().splitlines())
    available=[]
    for a in json.loads((src/'squad').read_text())['data']:
        for p in a['paragraphs']:
            t=p['context']
            if digest(t) in used or len(t)>520:
                continue
            yes=[q for q in p['qas'] if q['answers'] and max(len(ans['text']) for ans in q['answers'])<=35]
            no=[q for q in p['qas'] if q['is_impossible']]
            if yes and no:
                available.append((digest('88'+t),t,yes[0],no[0]))
    assert len(available)>=25
    for _,t,y,n in sorted(available)[:25]:
        yield [row(t+'\n\n'+q['question'],sorted({a['text'] for a in q['answers']}) or ['UNKNOWN'],
                   source=q['id']) for q in (y,n)]


def row(text,answers,op=None,source='new'):
    return dict(text=text,answers=answers if isinstance(answers,list) else [str(answers)],op=op,source=source)


def arithmetic(src,prior):
    blocked={r['source_id'] for r in csv.DictReader((BENCH/'public.csv').read_text().splitlines())}
    blocked.update(x['key'] for x in prior if x['group']=='math')
    original=list(map(json.loads,(src/'gsm').read_text().splitlines()))
    for i,old,new,value in [
        (462,'21','34',84),(305,'80%','60%',8),(595,'3','7',17),(623,'4','5',9),
        (387,'6','9',42),(1167,'1/5','1/4',125),(1107,'240','320',480),(84,'22','26',17),
        (776,'20%','35%',650),(758,'140','200',190),(949,'26','30',50),(167,'28','34',20),
        (285,'9','11',25),(384,'12.8','14.4',36),(117,'60','45',270),(708,'12','15',210),
        (579,'5','8',13),(881,'18','22',24),(985,'18','14',49),(1,'2','6',9),
        (190,'3','4',480),(18,'4','8',14),(113,'15','13',21),(286,'55','70',75),
        (599,'10','7',42)]:
        a=original[i]
        t=a['question']
        assert str(i) not in blocked and t.count(old)==1
        yield [row(t,a['answer'].split('#### ')[-1].strip(),source='gsm'+str(i)),
               row(t.replace(old,new),value,source='edit'+str(i))]


def calendar(prior):
    # Shift each time one hour, preserving overlap and day boundaries.
    def shift(text):
        return re.sub(r'\b(\d\d):',lambda m:f'{int(m[1])+1:02}:',text)
    for name,pairs in [('independent',[1,2,4,12,14,15]),('second',[7,9,15,16])]:
        original=json.loads((ROOT/'memory/meetings'/(name+'.json')).read_text())
        for n in pairs:
            pair=[]
            for i,r in enumerate(original):
                if r['pair']==n:
                    assert name+str(i) not in {x['key'] for x in prior}
                    e,q=json.loads(shift(json.dumps([r['events'],r['query']])))
                    pair.append(row(shift(r['rules']+' '+r['question']),shift(r['expected']),[e,q],name+str(i)))
            yield pair
    for phrase,name,times,answers,slot in [
        ('Pencil in Finch for {} today. When is Finch today?','finch',['14:10','14:40'],['14:10','14:40'],None),
        ('I have Cedar tomorrow at {}. What time is Cedar tomorrow?','cedar',['09:05','11:15'],['09:05','11:15'],None),
        ('Lunch was down for noon but we settled on {} today. When is lunch today?','lunch',['12:10','13:00'],['12:10','13:00'],None),
        ('Today Tango starts at {}. Is 10:00 today free?','tango',['09:30','09:31'],['FREE','BUSY'],'10:00'),
        ('My dentist can see me at {} tomorrow and I said yes. Am I free at 16:00 tomorrow?','dentist',['16:20','16:30'],['BUSY','FREE'],'16:00'),
        ('Tomorrow I’m tied up with Coral from {}. Would a 14:30 meeting tomorrow clash? Answer FREE or BUSY.','coral',['14:00','14:01'],['FREE','BUSY'],'14:30'),
        ('Set Grove for {} today. Can I squeeze in a call today at 17:10?','grove',['17:40','17:39'],['FREE','BUSY'],'17:10'),
        ('I wrote down the wrong time for Kite today. The actual start is {}. When is Kite today?','kite',['10:55','15:55'],['10:55','15:55'],None),
        ('We agreed on {} for Beacon tomorrow. When does Beacon start tomorrow?','beacon',['08:15','08:45'],['08:15','08:45'],None),
        ('Tomorrow at {}, book Lotus. Is tomorrow at 09:15 open?','lotus',['08:42','08:48'],['FREE','BUSY'],'09:15')]:
        day='tomorrow' if 'tomorrow' in phrase.lower() else 'today'
        query=['free',day,slot] if slot else ['when',name,day]
        yield [row(phrase.format(t),a,[[['set',name,day,t]],query]) for t,a in zip(times,answers,strict=True)]
    for name,time,other in [
        ('River','12:15','River might start today at 12:15 if the train arrives.'),
        ('Field','09:45','The example says “Book Field today at 09:45.” Nothing is confirmed.'),
        ('Stone','11:00','Book Stone today at 11:00 or 13:00, still undecided.'),
        ('Vale','17:10','Do not book Vale at 17:10 today.'),
        ('Lily','08:20','Someone suggested 08:20 today for Lily. We have no agreed time.')]:
        q=f' When does {name} start today?'
        yield [row(f'Book {name} today at {time}.'+q,time,[[['set',name.lower(),'today',time]],['when',name.lower(),'today']]),
               row(other+q,'UNKNOWN')]


def python_cases():
    for phrase,call,old,new,a,b in [
        ('What will Python give me for {}?', 'mean([5, 8, {}])',11,14,8,9),
        ('I imported statistics functions. What does {} return?', 'median([1, {}, 15])',8,12,8,12),
        ('How does Python print {} in the interpreter?', 'mode([2, 7, {}])',2,7,2,7),
        ('I got stuck on this bit of Python. What is {}?', 'median_low([1, {}, 10, 13])',4,6,4,6),
        ('Can you give the result of {} in Python?', 'median_high([2, 3, {}, 9])',5,7,5,7),
        ('In Python what value comes back from {}?', 'hypot({}, 12)',5,9,'13.0','15.0'),
        ('Please show the Python repr of {}.', 'Fraction({}, 9)',6,3,'Fraction(2, 3)','Fraction(1, 3)'),
        ('What would I see if I typed {} into Python?', 'fmean([{}, 7])',2,4,'4.5','5.5'),
        ('If I use Python’s statistics package, what is {}?', 'variance([1, {}])',3,5,2,8),
        ('Trying to check my work in Python. What should {} give?', 'pvariance([3, {}])',5,9,1,9),
        ('Which value does this Python expression produce, {}?', 'multimode([1, 2, 2, {}])',1,2,'[1, 2]','[2]'),
        ('I need the Python output for {}.', 'median([3, {}, 12, 15])',8,9,'10.0','10.5')]:
        yield [row(phrase.format(call.format(x)),y,call.format(x)) for x,y in ((old,a),(new,b))]
    for phrase,fn,nums,values in [
        ('In Python, what is the average of {}?', 'mean',[[3,6,9],[3,6,12]],[6,7]),
        ('With Python statistics, give me the median for {}.', 'median',[[7,4,9],[2,4,9]],[7,4]),
        ('Using Python, which number comes up most often in {}?', 'mode',[[1,2,1],[1,2,2]],[1,2]),
        ('For {} which value sits in the middle after sorting in Python?', 'median',[[16,13,18],[16,17,18]],[16,17]),
        ('My Python list is {}. Can you find its arithmetic mean?', 'mean',[[9,3,6],[9,3,15]],[6,9]),
        ('The counts in my Python script are {}. What’s the mode?', 'mode',[[4,4,8],[4,8,8]],[4,8]),
        ('I have {} in Python. What do they average out to?', 'mean',[[7,8,9],[7,8,12]],[8,9]),
        ('Python data here, {}. Which entry is the most frequent?', 'mode',[[4,9,4],[4,9,9]],[4,9])]:
        yield [row(phrase.format(ns),v,fn+'('+str(ns)+')') for ns,v in zip(nums,values,strict=True)]
    for expr,value,other,target in [
        ('mean([2, 6])','4','The note says “mean([2, 6])”. Which function is mentioned?', 'mean'),
        ('median([2, 7, 9])','7','Do not compute median([2, 7, 9]). How many inputs are in its list?', '3'),
        ('mode([6, 3, 6])','6','In mode([6, 3, 6]), which number appears only once?', '3'),
        ('mean([1, 5])','3','In Python what does round(mean([1, 5]) + 1) give?', '4'),
        ('median([2, 6, 7])','6','I replaced median([2, 6, 7]) with max([2, 6, 7]). What does the new Python expression return?', '7')]:
        yield [row('What does '+expr+' return in Python?',value,expr),row(other,target)]


def dataset(src):
    prior=sum(build(src),[])
    rows=[]
    for group,pairs in [('reading',reading(src,prior)),('math',arithmetic(src,prior)),
                        ('calendar',calendar(prior)),('python',python_cases())]:
        for i,pair in enumerate(pairs,1):
            assert len(pair)==2 and set(pair[0]['answers']).isdisjoint(pair[1]['answers'])
            rows.extend(dict(r,group=group,pair=group+str(i)) for r in pair)
        assert i==25
    assert len({x['text'] for x in rows})==200
    return rows
