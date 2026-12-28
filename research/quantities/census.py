"""Before seeing the paired run, manually check the same-year census contrasts."""
import re
from switch import paired,Path,sys,json
from cases import nums

SECTIONS=(1884,1887,1943,1948,1952,1954,2609,2777,2815,2846,3115)
TERMS=r'(people|housing units|households|families)'


def inspect(rows):
    out=[]
    for sid in SECTIONS:
        xs=[r for r in rows if r['section']==f'history_{sid}']
        assert len(xs)==2
        for t in xs:
            names=re.findall(TERMS,t['q'].lower())
            assert len(names)==2
            inputs=[]
            for term in names:
                number=re.search(r'([\d,]+) '+term+r'\b',t['doc'])[1]
                inputs.append(int(number.replace(',','')))
            a,b=inputs
            assert a-b==int(t['gold'])
            out.append(dict(section=t['section'],uid=t['uid'],terms=names,values=inputs,gold=t['gold']))
    return out


def review(inputs,d):
    by_id={r['uid']:r for r in map(json.loads,(d/'switch.jsonl').read_text().splitlines())}
    rows=[dict(t,given=by_id[t['uid']]['gap'][2]) for t in inputs]
    return dict(documents=len(rows)//2,questions=len(rows),hits=sum(r['given']==r['gold'] for r in rows),
                changed=sum(a['given']!=b['given'] for a,b in zip(rows[::2],rows[1::2])),
                both=sum(a['given']==a['gold'] and b['given']==b['gold'] for a,b in zip(rows[::2],rows[1::2])),rows=rows)


if __name__=='__main__':
    t,v,*rest=map(Path,sys.argv[1:])
    inp=inspect(paired(t,v))
    print(json.dumps(review(inp,rest[0]) if rest else inp,indent=1))
