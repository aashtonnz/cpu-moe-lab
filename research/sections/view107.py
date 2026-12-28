"""Static local visualisation. Show held model tokens separately from ordered output."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parent

def build(d,output):
    info=json.loads((ROOT/'results.json').read_text())
    info['items']=json.loads((ROOT/'tasks.json').read_text())
    for row,line in zip(info['rows'],(d/'live.jsonl').read_text().splitlines(),strict=True):
        r=json.loads(line)
        assert row['m']==r['m'] and row['i']==r['i']
        assert row['text']==bytes.fromhex(r['hex']).decode()
        history=[]
        count=0
        delivery={j:(b,t) for j,b,t in r['events']}
        n=len(r['sizes'])
        lengths=[0]*n
        done=[False]*n
        cursor=0
        for j,(ts,round_) in enumerate(r['rounds']):
            for col in round_.split():
                i,y,p=col.split(':')
                i=int(i)
                if int(y)>=0:
                    lengths[i]+=1
                    count+=1
                done[i]=int(y)<0 or lengths[i]==r['cap']
            front=next((a for a in range(n) if not done[a]),n-1)
            show=sum(lengths[:front+1])
            b,t=delivery.get(j,(cursor,ts))
            cursor=b
            history.append([t/1e6,count,show,len(bytes.fromhex(r['hex'])[:b].decode(errors='ignore'))])
        assert count==row['native'] and max(x-y for _,x,y,_ in history)==row['backlog']
        row['timeline']=history
    raw=json.dumps(info,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    output.write_text((ROOT/'template.html').read_text().replace('__DATA__',raw))


if __name__=='__main__':
    build(*map(Path,sys.argv[1:]))
