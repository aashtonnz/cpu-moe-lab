"""Build development cases outside the v1 questions. Do not execute any example."""
import ast
import csv
import decimal
import doctest
import fractions
from hashlib import sha256
import json
import math
from pathlib import Path
import statistics
import textwrap

ROOT=Path(__file__).resolve().parents[2]
BENCH=ROOT/'research/benchmark'
SOURCES={
    'gsm':'3730d312f6e3440559ace48831e51066acaca737f6eabec99bccb9e4b3c39d14',
    'squad':'80a5225e94905956a6446d296ca1093975c4d3b3260f1d6c8f68bc2ab77182d8',
}
RULES={
    'calendar':'Every meeting lasts 30 minutes. A new time replaces the old one. A cancellation removes the meeting. A new booking may start exactly when a previous one ends. Reply only HH:MM or UNKNOWN for a start time, FREE or BUSY for a new booking.',
    'python':'What does the Python 3.12 interactive prompt display? Assume the named standard library functions are imported, D is Decimal and F is Fraction. Return only the exact representation, including quotes where appropriate.',
    'reading':'Use only the passage. Give the shortest exact span that answers the question or just UNKNOWN if the evidence is missing.',
    'math':'Return only the final number. Omit units and explanation.',
}


def digest(s):
    return sha256(s.encode()).hexdigest()


def rank(s):
    return digest('cpu-architecture-review-v1/'+str(s))


def python_examples():
    found={}
    for mod in (statistics,fractions,decimal,textwrap,math):
        for d in doctest.DocTestFinder().find(mod):
            for ex in d.examples:
                s,w=ex.source.strip(),ex.want.strip()
                if not w or len(w)>45 or len(s)>115 or '\n' in s+w or '...' in w or '#' in s:
                    continue
                try:
                    tree=ast.parse(s,mode='eval')
                except SyntaxError:
                    continue
                names={n.id for n in ast.walk(tree) if isinstance(n,ast.Name)}
                if not names or any(n.startswith('_') or n not in set(statistics.__all__)|{'Fraction','F','D','Decimal','textwrap','hypot','round','float'} for n in names):
                    continue
                assert found.setdefault(s,w)==w
    return [item('python',digest(s)[:16],[RULES['python']+'\n\n>>> '+s],[found[s]]) for s in sorted(found,key=rank)]


def item(group,key,turns,answers,pair=None):
    return dict(group=group,key=str(key),turns=turns,answers=answers,pair=pair)


def build(folder):
    for k,h in SOURCES.items():
        assert sha256((folder/k).read_bytes()).hexdigest()==h
    support,test=[],[]
    v1=list(csv.DictReader((BENCH/'public.csv').read_text().splitlines()))
    blocked={r['source_id'] for r in v1}
    contexts={r['text_sha256'] for r in v1}
    contexts.update((BENCH/'prior_context_hashes.txt').read_text().splitlines())
    reading=[]
    for article in json.loads((folder/'squad').read_text())['data']:
        for p in article['paragraphs']:
            s=p['context']
            if len(s)>780 or digest(s) in contexts:
                continue
            for q in p['qas']:
                if q['id'] in blocked or len(q['question'])>200:
                    continue
                answers=list(dict.fromkeys(a['text'] for a in q['answers'])) or ['UNKNOWN']
                if max(map(len,answers))>72:
                    continue
                reading.append((rank(q['id']),s,item('reading',q['id'],[RULES['reading']+'\n\n'+s+'\n\n'+q['question']],answers)))
    for missing in (True,False):
        chosen=[]
        for _,s,x in sorted(reading):
            if (x['answers']==['UNKNOWN'])!=missing or digest(s) in contexts:
                continue
            contexts.add(digest(s))
            chosen.append(x)
            if len(chosen)==20:
                break
        support+=chosen[:8]
        test+=chosen[8:]
    gsm=[(i,r) for i,r in enumerate(map(json.loads,(folder/'gsm').read_text().splitlines())) if str(i) not in blocked and len(r['question'])<=600]
    math_cases=[item('math',i,[RULES['math']+'\n\n'+r['question']],[r['answer'].split('#### ')[-1].strip()])
                for i,r in sorted(gsm,key=lambda x:rank(x[0]))[:40]]
    for pool in [math_cases,python_examples()]:
        support+=pool[:16]
        test+=pool[16:40]
    for name,count,out in [('independent',4,support),('second',6,test)]:
        rows=json.loads((ROOT/'memory/meetings'/(name+'.json')).read_text())
        for start in (1,11):
            chosen=sorted(range(start,start+10),key=lambda x:rank(name+str(x)))[:count]
            for i,row in enumerate(rows):
                if row['control'] is None and row['pair'] in chosen:
                    out.append(item('calendar',name+str(i),[RULES['calendar']+'\n\n'+row['rules'],row['question']],[row['expected']],row['pair']))
    assert all(sum(x['group']==k for x in cases)==n for k in RULES for cases,n in [(support,16),(test,24)])
    assert len({tuple(x['turns']) for x in support+test})==160
    return sorted(support,key=lambda x:rank(x['key'])),sorted(test,key=lambda x:rank(x['key']))


if __name__=='__main__':
    import sys
    print(len(python_examples()))
    for cases in build(Path(sys.argv[1])):
        print(len(cases),digest(json.dumps(cases,sort_keys=True)))
