"""Synthetic two-property supervision. No test cases are imported here."""
from random import Random

# Roles are interchangeable in the generator. No role gets a fixed position.
ROLES={
 'owner':('owns','owned by'),
 'operator':('operates','operated by'),
 'publisher':('publishes','published by'),
 'author':('wrote','written by'),
 'designer':('designed','designed by'),
 'manufacturer':('manufactures','manufactured by'),
 'manager':('manages','managed by'),
 'founder':('founded','founded by'),
 'coach':('coaches','coached by'),
 'sponsor':('sponsors','sponsored by'),
 'director':('directs','directed by'),
 'editor':('edits','edited by'),
}
FIRST='Indigo White Thistle Fred Clair Bridge Ford Kite Dawn Mary Stone Cap Maple Brick York Angel Bell Amber Shell Helen Greg Grey Gold Heron Anna Wave Max Joe Rain Harry John Swan Bolt Eric Pearl Clyde Hugo Fern Ben Grace Amy Aster Jay Brook Basil Rose Storm Fine Emma April Fox Glen Toby Laura Mask Cole Jack Ted'.split()
LAST='Wells Farm Ball Cook Design Park Studio Art Works Market West Port Ray North Mall Gill Clark Green Square Museum Group Brown Books Clark Union Jones Grey Media Company Town Ford Trust Lake Hall College Line Music Fire Road Hill Smith Street Club Systems Ward Team Evans Smith Co Candy Jet Walk Turner Scott Rail Labs Mill Theater'.split()


def request(subject,roles):
    return f'Give the current {roles[0]} and {roles[1]} of {subject}.'


def generate(n,seed):
    rng=Random(seed)
    out=[]
    for _ in range(n):
        first=rng.sample(FIRST,4)
        last=rng.sample(sorted(w for w in set(LAST) if not any(sub in w for sub in first)),4)
        x,a,b,c=[f+' '+l if j==0 or rng.random()<.85 or any(f in w and f!=w for w in first) else f for j,(f,l) in enumerate(zip(first,last))]
        p,q=rng.sample(list(ROLES),2)
        v,w=ROLES[p]
        y,z=ROLES[q]
        def fact(r,m,v,w):
            return rng.choice([f'{m} {v} {x}.',f'{x} is {w} {m}.',
                               f'The {r} of {x} is {m}.',f'{m} is the {r} of {x}.'])
        main=fact(p,a,v,w)
        other=fact(q,b,y,z)
        kind=rng.randrange(15)
        if kind==0:
            note=f'{x} is {w} {a} and {z} {b}.'
        elif kind==1:
            note=f'{a} {v} {x}, while {b} {y} it.'
        elif kind==2:
            note=f'{x} has {a} as its {p} and {b} as its {q}.'
        else:
            if kind==3: main=f'{c} is no longer the {p} of {x}. {main}'
            if kind==4: main=f'The {p} of {x} is {a}, not {c}.'
            if kind==5: main=f'{c} was wrongly listed as the {p} of {x}. {main}'
            if kind==6: main=f'{main} Disregard a previous report naming {c} as {p}.'
            if kind==7: main=f'For {x}, replace {c} with {a} as {p}.'
            if kind==8: main=f'{c} used to be the {p} of {x}, but {a} took over.'
            if kind==9:
                main=f'{c} might be the {p} of {x}. Nothing is confirmed.'
                a=None
            if kind==10:
                main=f'The report that {c} {v} {x} has been withdrawn.'
                a=None
            if kind==11:
                main=f'{x} has no confirmed {p}.'
                a=None
            if kind==12:
                main=f'{c} was proposed as {p} for {x} but declined.'
                a=None
            note=' '.join(rng.sample([other,main],2))
        roles=[p,q]
        gold=[a,b]
        if rng.randrange(2):
            roles.reverse()
            gold.reverse()
        assert all(s is None or note.count(s)==1 for s in gold)
        out.append(dict(name=x,roles=roles,request=request(x,roles),source=note,key=gold))
    return out
