"""Supplementary control. Change role nouns and syntax independently of the names."""
from run101 import Reader,Path,json,sys,cases,request,sha,ROOT
import random


def samples():
    rng=random.Random(10104)
    pairs=cases()[::2]
    for j in range(8):
        f,n=pairs[j],pairs[j+8]
        for k in range(8):
            x=f['name']
            a,b=rng.sample(n['key'],2)
            rev=k%2
            unknown=k in (2,3,6,7)
            for g,roles in [('familiar',f['roles']),('new',n['roles'])]:
                p,q=roles
                values=[None if unknown else a,b]
                plain=[f'{a} is the {p} of {x}.' if not unknown else f'{x} has no confirmed {p}.',
                       f'The {q} of {x} is {b}.']
                other=[f'{x} credits {a} as {p}.' if not unknown else f'{a} has yet to be confirmed as {p} of {x}.',
                       f'For {x}, the person in the role of {q} is {b}.']
                for style,parts in [('plain',plain),('different',other)]:
                    if rev:
                        parts.reverse()
                    asking=roles[::-1] if k>=4 else roles
                    yield dict(i=8*j+k,group=g,style=style,request=request(x,asking),
                               source=' '.join(parts),key=values[::-1] if k>=4 else values)


def tally(rows):
    assert [{k:r[k] for k in ('i','group','style','request','source','key')} for r in rows]==list(samples())
    out={}
    for group in ('familiar','new'):
        for style in ('plain','different'):
            rs=[r for r in rows if r['group']==group and r['style']==style]
            for m in ('joint','qa','order'):
                out[group+'_'+style+'_'+m]=dict(n=len(rs),both=sum(r[m]==r['key'] for r in rs),
                    unknown=sum(r[m]==r['key'] and None in r['key'] for r in rs))
    return out


def run(path,web,d):
    reader=Reader(path,d,web)
    rows=list(samples())
    for row in rows:
        for m in ('joint','qa','order'):
            row[m]=[s['value'] for s in reader.run(m,row['request'],row['source'])['picks']]
    (d/'shift.json').write_text(json.dumps(rows,ensure_ascii=False)+'\n')


if __name__=='__main__':
    if len(sys.argv)==4:
        run(*map(Path,sys.argv[1:]))
    src=Path(sys.argv[-1])/'shift.json'
    print(json.dumps(dict(groups=tally(json.loads(src.read_text())),trace=sha(src)),indent=2))
