"""Generate a short arithmetic note from quantities alone. No answer selector."""
import re
from decimal import Decimal

D=Decimal
UNITS={}
for name,scale,words in [
    ('g',1000,'kg kilogram kilograms'),('g',1,'g gram grams'),
    ('mL',1000,'l litre litres liter liters'),('mL',1,'ml millilitre millilitres milliliter milliliters'),
    ('cm',100,'m metre metres meter meters'),('cm',1,'cm centimetre centimetres centimeter centimeters'),
    ('min',1,'min mins minute minutes'),('min',60,'h hr hrs hour hours'),
    ('dollars',1,'dollar dollars'),('dollars','0.01','cent cents')]:
    for word in words.split():
        UNITS[word]=(name,D(scale))
NUM=r'\d{1,6}(?:\.\d{1,3})?'
TERM=re.compile(r'(?<![\w.$:+-])(?:(?P<clock>(?:[01]?\d|2[0-3]):[0-5]\d)|'
                r'\$(?P<cash>'+NUM+r')|(?P<num>'+NUM+r')\s*(?P<unit>'+'|'.join(UNITS)+r'))(?!\w)',re.I)
COUNT=re.compile(r'(?<![\w.$:+-])(\d{1,4})\s+[a-z]+(?:\s+[a-z]+)?\s+(?:of|at|weighing|holding|costing)\s*$',re.I)


def fmt(x):
    return format(x.normalize(),'f')


def facts(text):
    result=[]
    for t in TERM.finditer(text):
        if t['clock']:
            h,m=t['clock'].split(':')
            unit,n='clock',D(h)*60+D(m)
        elif t['cash']:
            unit,n='dollars',D(t['cash'])
        else:
            unit,scale=UNITS[t['unit'].lower()]
            n=scale*D(t['num'])
        count=COUNT.search(text[:t.start()]) if unit!='clock' else None
        k=D(count[1]) if count else D(1)
        label=t.group()
        if fmt(n)!=t['num'] and not t['cash'] and not t['clock']:
            label+=f' ({fmt(n)} {unit})'
        if count: label=f'{fmt(k)} × {label}'
        result.append((unit,n*k,label))
    return result


def work(text):
    if len(text)>1800 or re.search(r'\b(?:cancelled|obsolete|ignore|replaced|correction|instead|formerly)\b',text,re.I):
        return ''
    items=facts(text)
    clocks=sorted((n,s) for u,n,s in items if u=='clock')
    values=[(u,n,s) for u,n,s in items if u!='clock']
    if clocks:
        if len(clocks)!=2 or len(values)!=1 or values[0][0]!='min': return ''
        (a,x),(b,y)=clocks
        _,n,label=values[0]
        return f'{y} minus {x} = {fmt(b-a)} min on one day. Compare {label} = {fmt(n)} min.'
    if len(values) not in (2,3) or len({u for u,_,_ in values})!=1: return ''
    unit=values[0][0]
    ordered=sorted((n,s) for _,n,s in values)
    (a,x),(b,y)=ordered[:2]
    if len(ordered)==3:
        c,z=ordered[2]
        return f'{x} + {y} = {fmt(a+b)} {unit}. Compare {z} = {fmt(c)} {unit}.'
    return f'{x} = {fmt(a)} {unit}. {y} = {fmt(b)} {unit}. Difference = {fmt(b-a)} {unit}.'
