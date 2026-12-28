"""Author reference. Use ordinary branches and enumerate unknowns independently."""
from itertools import product

def decide(i,v,values):
    a,b,c,d,e=values
    if i==0:
        if e or not (a and b):
            return False
        return c if v else c or d
    if i==1:
        if e and not v:
            return True
        if d:
            return False
        if e:
            return True
        return a and (b or c)
    if i==2:
        if e:
            return False
        if a and v:
            return True
        if d:
            return False
        return a or (b and c)
    if i==3:
        if not a or (d and not e):
            return False
        if d and v:
            return b
        return b or c
    if i==4:
        if d:
            return False
        if a:
            return b or c
        if not e:
            return False
        return b or (bool(v) and c)
    if i==5:
        if d:
            return False
        if e or (v and b):
            return True
        if c:
            return False
        return a or b
    raise ValueError('domain')

def expected(i,v,case):
    choices={'0':[False],'1':[True],'?':[False,True]}
    outcomes={decide(i,v,values) for values in product(*(choices[x] for x in case))}
    return 'U' if len(outcomes)>1 else 'Y' if True in outcomes else 'N'
