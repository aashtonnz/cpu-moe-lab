"""Offline ledger check with Python's standard library. No model files required."""
import hashlib,json,sys,statistics,csv
from pathlib import Path

def audit(root):
    def read(rel):
        return json.loads((root/rel).read_text())
    meta=read('recorded/meta.json')
    def sha(p):
        return hashlib.sha256(p.read_bytes()).hexdigest()
    for name in ('anchors.json','live.jsonl'):
        assert sha(root/'recorded'/name)==meta['files'][name]
    assert sha(root/'recorded/fit.json')==meta['fit']
    assert sha(root/'recorded/sweep.json')==read('recorded/fit.json')['sweep']
    assert sha(root/'lock.sha256')==meta['lock']
    for name in ('budget','train','design','lock','analysis','review'):
        for line in (root/(name+'.sha256')).read_text().splitlines():
            expected,path=line.split()
            p=root.parents[1]/path
            if path.startswith('stage2-runs/'):
                p=root/'recorded'/p.name
            assert sha(p)==expected,path
    grades={key:(flag=='1',note) for key,flag,note in csv.reader((root/'review.tsv').read_text().splitlines(),delimiter='\t')}
    s=read('results.json')
    rows=s['rows']
    assert len(rows)==len({(r['i'],r['m']) for r in rows})==40
    for line,r in zip((root/'recorded/live.jsonl').read_text().splitlines(),rows,strict=True):
        live=json.loads(line)
        i,m=r['i'],r['m']
        assert (i,m)==(live['i'],live['m'])
        text=bytes.fromhex(live['hex']).decode()
        assert text==r['text']
        key=hashlib.sha256(f'106/{i}/{text.strip()}'.encode()).hexdigest()[:12]
        assert key==r['key'] and grades[key]==(r['content'],r['why'])
        assert r['accepted']==(r['content'] and r['clean'] and r['valid'] and live['stop']=='eog')
        assert r['end_ms']==live['end_ns']/1e6 and r['native']==len(live['events'])
        assert all(0<=a<b<=live['end_ns'] and used==live['prompt']+j for j,n,used,t,a,b,p in live['calls'])
        assert live['events'][-1][1]==len(text.encode())
        assert r['qualified']==(r['raw'] if r['accepted'] and r['smooth'] else 0)
    for m,g in s['groups'].items():
        rs=[r for r in rows if r['m']==m]
        assert len(rs)==8 and g['passes']==sum(r['accepted'] for r in rs)
        assert g['median_raw']==statistics.median(r['raw'] for r in rs)
        assert g['seconds']==sum(r['end_ms'] for r in rs)/1000
        assert g['whole']==sum(r['visible'] for r in rs)/g['seconds']
        print(m,g['passes'],'of 8,',round(g['whole'],2),'visible tokens/s including wait')
    for v in read('probe.json')['test']['results'].values():
        for key in ['n','hits','known']:
            assert v['late'][key]==sum(o[key] for o in v['by_offset'][7:])
    print('40 logged attempts and summaries verified')


if __name__=='__main__':
    audit(Path(__file__).resolve().parent)
