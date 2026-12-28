"""Expand matched pairs without exposing labels or rubrics to inference."""
from pathlib import Path
import re
import hashlib

HERE=Path(__file__).parent
BIG='3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597'
SMALL='9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031'


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def pairs(name):
    rows=[]
    for line in (HERE/(name+'.tsv')).read_text().splitlines():
        key,s,*notes=line.split('\t')
        assert key in ('Y','N')
        parts=re.split(r'[{|}]',s)
        assert len(parts)==4
        for j,v in enumerate(parts[1:3]):
            rows.append((parts[0]+v+parts[3],(1 if key=='Y' else -1)*(-1)**j,notes))
    return rows


if __name__=='__main__':
    for s,_,_ in pairs('train'):
        print(s)
