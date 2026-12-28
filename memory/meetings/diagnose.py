"""After scoring, isolate rejection by the shared checks using reference fields."""
from collections import Counter
import json
from pathlib import Path
import sys
from schedule import tokenize, language, Clarify


def oracle(row):
    clauses=row['rules'].strip().removesuffix('.').split('.')+[row['question'].strip().removesuffix('?')]
    records=row['events']+[row['query']]
    for text,record in zip(clauses,records,strict=True):
        op={'set':'assign','cancel':'withdraw','when':'query','free':'query'}[record[0]]
        try:
            low=[m[0].lower() for m in tokenize(text.strip())]
            fields={'when':['label','day'],'free':['day','destination'],
                    'set':['label','day','destination'],'cancel':['label']}[record[0]]
            roles=['other']*len(low)
            for value,role in zip(record[1:],fields,strict=True):
                if low.count(value)!=1:
                    raise ValueError((text,record,'Ambiguous reference'))
                roles[low.index(value)]=role
            language(low,op,record,roles)
        except Clarify as exc:
            return dict(reason=str(exc),text=text.strip())
    return None


if __name__=='__main__':
    for name in ('independent','second'):
        data=json.loads(Path(__file__).with_name(name+'.json').read_text())
        results=[dict(pair=r['pair'],control=r['control'],failure=oracle(r)) for r in data if r['events']]
        print(name,Counter(r['failure']['reason'] if r['failure'] else 'passed'
                           for r in results if r['pair']))
        print('Control bases passed',sum(not r['failure'] for r in results if r['control']))
        (Path(sys.argv[1])/(name+'-diagnostic.json')).write_text(json.dumps(results,indent=2)+'\n')
