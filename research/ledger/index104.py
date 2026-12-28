"""A source-linked, lexical quantity index with independent lookups. Standard library only."""
import re
from time import perf_counter_ns as clock

TOKEN=re.compile(r"[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+(?:\.\d+)?|[^\W\d_]+|[$£€%]|[,;:]|[.!?]")
SENT=re.compile(r'\S.*?(?:[.!?](?=\s|$)|\n|$)')
SUM={'sum','total','combined','combine','altogether','together','plus','overall','jointly','joint'}
DIFF={'more','fewer','less','longer','shorter','difference','gap','exceed','exceeds','exceeded','apart','extra','larger','smaller','greater'}
JOIN=['than','versus','vs','plus','and','compared','over','between']
SKIP=set('a an the did do does how many much what who where which were was are is had has have of in on to for during this that at as from by with his her its their it our they we he she both between across there all or each these those would be been being out but into taken add up amount number two then another reported recorded there per same also just only respectively'.split())|DIFF|SUM|set(JOIN)
TIMES=set('monday tuesday wednesday thursday friday saturday sunday january february march april may june july august september october november december morning afternoon evening night today yesterday spring summer autumn winter'.split())
PUNCT={',',';',':','.','!','?'}
CURRENCY={'$':'dollar','£':'pound','€':'euro','%':'percent'}


def word(w):
    w=w.casefold()
    if w in SKIP or w in PUNCT:
        return ''
    if w in CURRENCY:
        return CURRENCY[w]
    if w.endswith('ies') and len(w)>4:
        return w[:-3]+'y'
    if w.endswith(('xes','ches','shes','sses')):
        return w[:-2]
    if w.endswith('s') and not w.endswith(('ss','us','is')) and len(w)>3:
        return w[:-1]
    return w


def role(w):
    if w.casefold() in TIMES or w.isdigit():
        return 'time'
    return 'name' if w[0].isupper() else 'term'


def parse(s):
    ts=list(TOKEN.finditer(s))
    words=[m[0] for m in ts]
    keys=[word(w) for w in words]
    dates={k for k,w in enumerate(words) if w.casefold() in TIMES or
           (w.isdigit() and 1500<=int(w)<=2100 and
            (k==0 or words[k-1].lower() in ('in','by','for','of','during','since','from','to','between','and','the')))}
    quantities=[k for k,w in enumerate(words) if k not in dates and w.replace(',','').isdigit()]
    rows=[]
    for n,k in enumerate(quantities):
        prev=quantities[n-1] if n else -1
        after=quantities[n+1] if n+1<len(quantities) else len(ts)
        cuts=[j for j,w in enumerate(words) if w in PUNCT or w.lower() in ('and','but','while','whereas','plus','versus','then')]
        left=max([j+1 for j in cuts if prev<j<k],default=prev+1 if prev>=0 else 0)
        right=min([j for j in cuts if k<j<after],default=after)
        here=[j for j in range(left,right) if j!=k and keys[j]]
        time=[j for j in here if j in dates]
        if not time:
            past=[j for j in dates if j<k]
            if past:
                time=[max(past)]
            elif len(dates)==1:
                time=list(dates)
        names=[j for j in here if role(words[j])=='name' and j not in dates]
        if not names and n:
            names=[j for j in range(quantities[0]) if keys[j] and j not in dates and role(words[j])=='name']
        unit=next((keys[j] for j in (k-1,k+1) if 0<=j<len(keys) and words[j] in CURRENCY),None)
        if not unit:
            unit=next((keys[j] for j in here if j>k and j not in dates),None)
        attrs=[j for j in here if j not in names and j not in dates]
        terms=sorted({keys[j] for j in attrs+names+time if keys[j]})
        rows.append(dict(value=int(words[k].replace(',','')),start=ts[k].start(),end=ts[k].end(),terms=terms,
                         when=[keys[j] for j in time],names=[keys[j] for j in names],unit=unit))
    return rows


class Memory:
    def __init__(self):
        self.cache={}

    def refresh(self,doc):
        prior=self.cache
        self.cache={}
        rows=[]
        hits=0
        for m in SENT.finditer(doc):
            s=m[0]
            if s in prior:
                hits+=1
                facts=prior[s]
            else:
                facts=parse(s)
            self.cache[s]=facts
            for f in facts:
                rows.append(dict(f,start=m.start()+f['start'],end=m.start()+f['end']))
        self.rows=rows
        self.index={}
        for n,f in enumerate(rows):
            for key in f['terms']:
                self.index.setdefault(key,set()).add(n)
        return hits,len(self.cache)


def compile_query(q,index):
    tokens=TOKEN.findall(q)
    low=[w.casefold() for w in tokens]
    op='gap' if DIFF.intersection(low) else 'sum' if SUM.intersection(low) else 'copy'
    if op=='copy':
        return dict(op=op)
    cues=[(i,word(w),role(w)) for i,w in enumerate(tokens) if word(w)]
    known=[t for t in cues if t[1] in index]
    # Resolve the pair of contrasting labels across a connective, retaining unseen names.
    candidates=[t for t in cues if t in known or t[2] in ('time','name')]
    options=[]
    for k,w in enumerate(low):
        if w not in JOIN:
            continue
        for i,a,ra in candidates:
            for j,b,rb in candidates:
                if not i<k<j or a==b:
                    continue
                common=index.get(a,set()) & index.get(b,set())
                score=(4*(ra==rb)+2*(ra==rb and ra!='term')+3*(not common)
                       +int(a in index)+int(b in index)-.25*(j-i)-.4*JOIN.index(w))
                options.append((score,a,b))
    forced=False
    if options:
        _,a,b=max(options)
    elif len(candidates)>=2:
        a,b=[t[1] for t in candidates[-2:]]
        forced=True
    else:
        a,b='',''
        forced=True
    shared=sorted({w for _,w,_ in known}-{a,b})
    return dict(op=op,labels=[a,b],shared=shared,unresolved=forced)


def search(plan,mem,force):
    lists=[]
    for label in plan['labels']:
        ids=set(mem.index.get(label,set()))
        for key in plan['shared']:
            ids.intersection_update(mem.index.get(key,set()))
        lists.append(sorted(ids))
    pair=None
    why='insufficient evidence'
    if not plan['unresolved'] and all(len(xs)==1 for xs in lists):
        a,b=[xs[0] for xs in lists]
        if a!=b:
            pair=[a,b]
            why='two matches'
    elif any(len(xs)>1 for xs in lists):
        why='ambiguous evidence'
    if force and pair is None and len(mem.rows)>=2:
        def weight(pos,side):
            terms=mem.rows[pos]['terms']
            return 3*(plan['labels'][side] in terms)+sum(t in terms for t in plan['shared'])
        _,a,b=max((weight(a,0)+weight(b,1),-a,-b) for a in range(len(mem.rows))
                  for b in range(len(mem.rows)) if a!=b)
        pair=[-a,-b]
        why='forced'
    return lists,pair,why


def query(mem,doc,q,copy,force=False):
    start=clock()
    hits,size=mem.refresh(doc)
    index_ns=clock()-start
    plan=compile_query(q,mem.index)
    out=dict(plan=plan,hits=hits,size=size,n=len(mem.rows),index_ns=index_ns)
    if plan['op']=='copy':
        answer=copy(q,doc)
    else:
        lists,pair,why=search(plan,mem,force)
        out.update(matches=lists,pair=pair,reason=why)
        answer='UNKNOWN'
        if pair:
            a,b=[mem.rows[k]['value'] for k in pair]
            answer=str(a+b if plan['op']=='sum' else abs(a-b))
    answer.encode()
    return dict(out,answer=answer,ns=clock()-start)
