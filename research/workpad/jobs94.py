"""Prepare six comparisons, separating privileged notes from live extraction."""
import hashlib
import random
import json
from pathlib import Path
from quantities import work

HERE=Path(__file__).parent
MODELS={
 's':('LFM2.5-1.2B-Instruct-Q4_0.gguf','8ed288026e23958ad9dfa92d53ed773a8eee7125',
      '2ea801949d760cdf1a2cc04a54262c22c3c0c54f0769d57760c9adeb0e59233f'),
 'b':('Qwen3-4B-Instruct-2507-Q4_K_M.gguf','a06e946bb6b655725eafa393f4a9745d460374c9',
      '3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597')}
ARMS='SBADGX'
LABEL={'Y':'Yes','N':'No','U':'Unknown'}
PROMPT='Give one short sentence showing the decisive calculation or missing fact, then finish with Yes, No or Unknown. Check any work note against the question. The note can be wrong.'


def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()


def cases():
    out=[]
    for line in (HERE/'cases.tsv').read_text().splitlines():
        group,name,question,*extras=line.split('\t')
        left,alts=question.split('{')
        diff,right=alts.split('}')
        assert len(extras)==6 and extras[0]!=extras[3]
        for j,value in enumerate(diff.split('|')):
            answer,note,rubric=extras[3*j:3*j+3]
            out.append(dict(group=group,name=name,q=left+value+right,answer=answer,gold=note,rubric=rubric))
    assert len(out)==24 and len(set(r['q'] for r in out))==24
    return out


def jobs():
    rows=cases()
    for a in 'SB':
        yield 'warm'+a,-1,a,'Reply READY.',''
    order=[(i,m) for i in range(len(rows)) for m in ARMS]
    random.Random(9403).shuffle(order)
    for i,m in order:
        row=rows[i]
        # Only the diagnostic arms have any extra information passed here.
        note={'G':row['gold'],'X':rows[i^1]['gold'],'D':LABEL[row['answer']]}.get(m,'')
        tag=hashlib.sha256(f'94/{i}/{m}'.encode()).hexdigest()[:12]
        yield tag,i,m,row['q'],note


def prepare(method,q,supplied):
    if method in 'SBA': assert not supplied
    note=work(q) if method=='A' else supplied
    small=method!='B'
    body=PROMPT+'\nQuestion: '+q
    if note: body+='\nWork note: '+note
    s=('<|startoftext|>' if small else '')+'<|im_start|>user\n'+body+'<|im_end|>\n<|im_start|>assistant\n'
    return note,s.encode()
