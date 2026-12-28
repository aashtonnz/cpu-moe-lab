"""Turn the per-pass trace into a self-contained, clock-controlled comparison."""
import json
import sys
from decode97 import ROOT,Path,Tokenizer
from launch97 import tasks,question


def build(src,weights,d,out):
    data=json.loads(src.read_text())
    tok={m:Tokenizer.from_file(str(weights/(m+'.json'))) for m in ('block','serial')}
    # Results store stable token counts. Reconstruct exact prefixes from the trace.
    traces={(r['method'],r['i'],r['v']):r for r in map(json.loads,(d/'trace.jsonl').read_text().splitlines())}
    for row in data['rows']:
        m=row['method']
        t=tok['serial' if m=='serial' else 'block']
        raw=traces[m,row['i'],row['v']]
        for frame in row['frames']:
            s=t.decode(raw['ids'][:frame[1]],skip_special_tokens=True).strip().rstrip('\ufffd')
            assert row['text'].startswith(s)
            frame.append(len(s.encode('utf-16-le'))//2)
    data['tasks']=tasks()
    payload=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    out.write_text((ROOT/'template.html').read_text().replace('__DATA__',payload))


if __name__=='__main__':
    build(*map(Path,sys.argv[1:]))
