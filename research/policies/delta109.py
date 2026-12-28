"""Exploratory audit of every change proposed by the 30B policy compiler."""
from score109 import *

def differences(i,versions,space):
    a,b=(parse(v['rule']) for v in versions)
    out=dict(needed=[],extra=[],missed=[],wrong_direction=[],unchanged=[])
    for x in space:
        old,new=(expected(i,j,x) for j in (0,1))
        first,second=verdict(a,x),verdict(b,x)
        assert first==old
        if old==new:
            bucket='unchanged' if first==second else 'extra'
        elif first==second:
            bucket='missed'
        elif new!=second:
            bucket='wrong_direction'
        else:
            bucket='needed'
        out[bucket].append(x)
    return out

def summary(d):
    results=json.loads((d/'results.json').read_text())
    out={}
    for name in ['live','complete','all']:
        diff=[]
        for i,doc in enumerate(docs()):
            space=dict(live=doc['cases'],complete=WORLDS,all=SPACE)[name]
            versions=results['versions'][i*2:i*2+2]
            diff.append(differences(i,versions,space))
        out[name]=dict(counts={k:sum(len(z[k]) for z in diff) for k in diff[0]},domains=diff)
    assert out['live']['counts']['extra']==96-results['overall']['reuse']['live'][0]
    assert out['complete']['counts']['extra']==results['full_wrong']
    assert out['all']['counts']['extra']==results['all_wrong']
    return out

if __name__=='__main__':
    print(json.dumps(summary(Path(sys.argv[1])),separators=(',',':')))
