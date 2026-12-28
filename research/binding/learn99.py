"""Induce two-place English constructions and pairwise order preferences."""
from collections import Counter,defaultdict
import re
from data99 import triples


def words(prop):
    return re.sub('([a-z0-9])([A-Z])',r'\1 \2',prop).replace('_',' ').lower()


def align(a,b,s):
    # Only use a sentence with two unique, separable, literal endpoint mentions.
    a,b,s=a.lower(),b.lower(),s.strip().rstrip('.').lower()
    if min(len(a),len(b))<2 or a in b or b in a or any(c in s for c in '@#%'):
        return None
    if s.count(a)!=1 or s.count(b)!=1:
        return None
    found=list(re.finditer(r'(?<!\w)('+re.escape(a)+'|'+re.escape(b)+r')(?!\w)',s))
    if len(found)!=2:
        return None
    out=s
    for m in reversed(found):
        out=out[:m.start()]+('@' if m.group()==a else '#')+out[m.end():]
    if len(out)>66 or not re.fullmatch(r"[a-z @#'\-]+",out):
        return None
    return out


def evidence(row):
    # Count object order only for distinct properties with the same subject.
    fs=triples(row)
    for i,(a,p,b) in enumerate(fs):
        for c,q,d in fs[i+1:]:
            if a!=c or p==q or b.lower() in d.lower() or d.lower() in b.lower():
                continue
            for s in row['target']:
                s=s.lower()
                b1,d1=b.lower(),d.lower()
                if min(len(b1),len(d1))>=3 and s.count(b1)==s.count(d1)==1:
                    yield (p,q) if s.index(b1)<s.index(d1) else (q,p)


def train(rows):
    frames=defaultdict(lambda:defaultdict(set))
    transfer=defaultdict(set)
    orders=Counter()
    seen=set()
    for row in rows:
        fs=triples(row)
        seen.update(p for _,p,_ in fs)
        if len(fs)>1:
            orders.update(evidence(row))
            continue
        a,p,b=fs[0]
        for sent in row['target']:
            frame=align(a,b,sent)
            if not frame:
                continue
            frames[p][frame].add((a,b))
            # Induce reusable constructions only when the predicate occurs
            # literally and the remainder contains closed-class words alone.
            label=words(p)
            pattern=r'(?<!\w)'+re.escape(label)+r'(?!\w)'
            generic,n=re.subn(pattern,'%',frame)
            if n==1 and set(re.findall('[a-z]+',generic))<=set('the a an s is of'.split()):
                transfer[generic].add(p)
    def choose(candidates):
        return min(candidates,key=lambda f:(-len(candidates[f]),len(f),f))
    table={}
    for p,options in frames.items():
        winner=choose(options)
        if len(options[winner])>=2:
            table[p]=[winner,len(options[winner])]
    common=choose(transfer)
    return dict(seen=sorted(seen),table=table,common=common,support=len(transfer[common]),
                order={a+'|'+b:n for (a,b),n in sorted(orders.items())})


def margin(model,p,q):
    counts=model['order']
    a=counts.get(p+'|'+q,0)
    b=counts.get(q+'|'+p,0)
    return (a-b)/(a+b+2)


def sequence(model,fs):
    # Choose the most connected subject, then rank each group of its facts.
    remain=list(range(len(fs)))
    seq=[]
    while remain:
        subjects=Counter(fs[i][0] for i in remain)
        last=fs[seq[-1]][2] if seq else None
        subject=last if last in subjects else max(subjects,key=subjects.get)
        group=[i for i in remain if fs[i][0]==subject]
        def score(i):
            return sum(margin(model,fs[i][1],fs[j][1]) for j in group)
        seq.extend(sorted(group,key=score,reverse=True))
        remain=[i for i in remain if i not in group]
    return seq


def bind(frame,a,label,b):
    values={'@':a,'#':b,'%':label}
    return re.sub('[@#%]',lambda m:values[m.group()],frame)


def write(model,fs,transfer=True):
    seq=sequence(model,fs)
    chunks=[]
    details=[]
    for i in seq:
        a,p,b=fs[i]
        label=words(p)
        if b is None:
            kind='missing'
            frame='the % of @ is unknown'
            if not transfer:
                frame=None
        elif p in model['table']:
            frame=model['table'][p][0]
            kind='learned'
        elif transfer:
            kind='general'
            frame=model['common']
        else:
            kind='unbound'
            frame=None
        details.append([i,kind,frame])
        if frame is None:
            chunks.append([None,listing([fs[i]]),False])
            continue
        # Coordinate adjacent clauses only if both literally open with the
        # same subject slot, and never merge possessives or object-first text.
        merge=frame.startswith('@ ')
        if merge and chunks and chunks[-1][0]==a and chunks[-1][2]:
            chunks[-1][1]+=' and '+bind(frame[2:],a,label,b)
            chunks[-1][2]=False
        else:
            text=bind(frame,a,label,b)
            chunks.append([a,text[0].upper()+text[1:],merge])
    return ' '.join(s+'.' if a is not None else s for a,s,_ in chunks),details


def listing(fs):
    return '\n'.join(f'{a} | {p} | {b if b is not None else "unknown"}' for a,p,b in fs)
