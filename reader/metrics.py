"""SQuAD v1 normalization and best reference scores."""
import re
import string
from collections import Counter

def norm(text):
    no_punc=text.lower().translate(str.maketrans('','',string.punctuation))
    return ' '.join(re.sub(r'\b(a|an|the)\b',' ',no_punc).split())


def measure(answer,refs):
    a=norm(answer)
    exact=f1=0
    for ref in refs:
        b=norm(ref)
        exact=max(exact,int(a==b))
        n=sum((Counter(a.split()) & Counter(b.split())).values())
        f1=max(f1,2*n/(len(a.split())+len(b.split())) if n else 0)
    return exact,f1
