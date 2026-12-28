"""Make the complete offline viewer with standard Python."""
from score109 import docs,ROOT,Path,json,sys,expected,SPACE,verdict,parse

def payload():
    study=json.loads((ROOT/'feedback.json').read_text())
    data=dict(items=docs(),space=SPACE,gold=[],models={},learning=study['summary'])
    for i,_ in enumerate(data['items']):
        data['gold'].append([''.join(expected(i,v,x) for x in SPACE) for v in range(2)])
    for variant in ['small','large']:
        r=json.loads((ROOT/'recorded'/variant/'results.json').read_text())
        group=dict(costs=r['costs'],overall=r['overall'],exact=r['exact'],rules=[],direct=[])
        for obj in r['versions']:
            table=parse(obj['rule']) if obj['valid'] else None
            codes=''.join(verdict(table,x)[0] for x in SPACE)
            group['rules'].append(dict(text=obj['rule'],valid=obj['valid'],pred=codes,bad=len(obj['complete_errors'])))
            group['direct'].append(''.join(row['direct'] for row in r['rows'] if obj['i']==row['i'] and obj['v']==row['v']))
        data['models'][variant]=group
    return data

if __name__=='__main__':
    js=json.dumps(payload(),ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    Path(sys.argv[1]).write_text((ROOT/'template.html').read_text().replace('__DATA__',js))
