"""Read one JSON object per line. Arithmetic path only, with source evidence."""
from index104 import Memory,query
import sys,json


def live():
    memory=Memory()
    for line in sys.stdin:
        request=json.loads(line)
        if request.get('reset'):
            memory=Memory()
        doc=request['doc']
        reply=query(memory,doc,request['q'],lambda q,p:'Outside the arithmetic demo')
        reply['evidence']=[dict(r,text=doc[r['start']:r['end']]) for r in memory.rows]
        print(json.dumps(reply,ensure_ascii=False),flush=True)


if __name__=='__main__':
    live()
