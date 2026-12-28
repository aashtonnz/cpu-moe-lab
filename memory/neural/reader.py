"""Small CPU reader. Inference uses NumPy and the original routing evaluator."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import re
import sys

import numpy as np

from corpus import OPS, TAGS, MAX_WORDS, TOKEN
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from engine import Memory, WORD
from english import Clarify, label as check_category


def label(word):
    check_category(word)
    return word.lower()


OP_MIN = 0.72
ROLE_MIN = 0.65
DAYS = {'today','tomorrow'}
UNSUPPORTED = set("""or unless except excluding iffy yesterday week next later until since before after starting onwards onward
whenever during monday tuesday wednesday thursday friday saturday sunday weekend
morning evening afternoon tonight overnight noon midnight midday dawn dusk
former latter well plus alongside together besides including request demand
might may maybe possibly could neither either between over shouldnt without versus""".split())
UNRESOLVED = ('for now','as needed','as required','a day','one day','the day','this time',
              'short term','for the time being','if needed','on request','upon request')
VAGUE = set("""it them her him me us we they their he she that this those these you I
there here elsewhere unknown clarify somewhere someone anything others same other one
that last previous everything all most rest both any else then default fallback priority""".lower().split())


def tokens(text):
    original = text.replace('’', "'")
    found = [m for m in TOKEN.finditer(original) if m[0] not in (',','?','!')]
    if not found or len(found)>MAX_WORDS:
        raise Clarify("Empty or overly long clause")
    if any(not re.fullmatch(WORD,m[0]) for m in found):
        raise Clarify("Unsupported punctuation or name")
    return found


def top(logits):
    exp = np.exp(logits-logits.max(axis=-1,keepdims=True))
    return logits.argmax(axis=-1), exp.max(axis=-1)/exp.sum(axis=-1)


class Reader:
    def __init__(self, folder):
        folder = Path(folder)
        meta = json.loads((folder/'model.json').read_text())
        weights = folder/'reader.npz'
        if tuple(meta['ops']) != OPS or tuple(meta['tags']) != TAGS:
            raise ValueError('Incompatible tag inventory')
        if hashlib.sha256(weights.read_bytes()).hexdigest()!=meta['sha256']:
            raise ValueError('Model file digest mismatch')
        self.vocab = meta['vocab']
        with np.load(weights,allow_pickle=False) as archive:
            self.w = dict(archive)

    def layer(self, name, x):
        return x @ self.w[name+'.weight'].T + self.w[name+'.bias']

    def logits(self, words):
        ids = [self.vocab.get(s.lower(),1) for s in words]
        features = np.asarray([[s[0].isupper(),j==0,j==len(words)-1,k==1]
                               for j,(s,k) in enumerate(zip(words,ids))],np.float32)
        x = np.concatenate((self.w['emb.weight'][ids],features),axis=1)
        for name in ('first','second'):
            y = np.pad(x,((2,2),(0,0)))
            window = np.concatenate([y[k:k+len(x)] for k in range(5)],axis=1)
            x = np.maximum(self.layer(name,window),0)
        return self.layer('roles',x), self.layer('operation',x.max(axis=0))

    def clause(self, source, expected):
        matches = tokens(source)
        words = [m[0] for m in matches]
        logits, op = self.logits(words)
        oi, confidence = top(op)
        pred, prob = top(logits)
        fields = [dict(word=m[0],start=m.start(),end=m.end(),role=TAGS[int(t)],score=round(float(p),5))
                  for m,t,p in zip(matches,pred,prob)]
        info = dict(text=source, op=OPS[int(oi)], score=round(float(confidence),5), words=fields)
        if confidence<OP_MIN or prob.min()<ROLE_MIN:
            raise Clarify("Uncertain operation or word role")
        # Open vocabulary is for copied fields. Never skip an unfamiliar modifier.
        if any(w['role']=='other' and w['word'].lower() not in self.vocab for w in fields):
            raise Clarify("Unrecognized word outside a field")
        record = decode(info, expected)
        info['record'] = record
        return info

    def read(self, rules, question):
        if not (0<len(rules)<=4096 and 0<len(question)<=512):
            raise Clarify("Text length outside supported range")
        parts = rules.strip().removesuffix('.').split('.')
        if len(parts)>32 or any('?' in s for s in parts):
            raise Clarify('Expected separate statements')
        sources = [self.clause(part.strip(),'rule') for part in parts]
        events = tuple(s['record'] for s in sources)
        known = set()
        for e in events:
            if e[0]=='set':
                known.add(e[1])
            if e[0]=='withdraw' and e[1] not in known:
                raise Clarify('No such rule to withdraw')
        query = self.clause(question.strip().removesuffix('?'),'query')
        day, labels = query['record']
        return Memory(events),day,labels,sources,query

    def predict(self, rules, question):
        try:
            m,day,labels,sources,q = self.read(rules,question)
            return dict(events=m.events,day=day,labels=labels,sources=sources,query=q,
                        **asdict(m.decide(day,labels)))
        except Clarify as ex:
            return dict(answer='CLARIFY',reason=str(ex))


def decode(info, expected):
    op, words = info['op'], info['words']
    low = [w['word'].lower() for w in words]
    seen = set(low)
    if op=='reject' or (op=='query') != (expected=='query'):
        raise Clarify("Unexpected clause type")
    phrase = ' ' + ' '.join(low) + ' '
    if seen & UNSUPPORTED or any(f' {part} ' in phrase for part in UNRESOLVED):
        raise Clarify("Unsupported condition or alternative")
    fallback = op=='default' and bool(re.fullmatch(
        r'if (?:nothing matches|no (?:label|rule) (?:matches|applies)) use [a-z-]+',
        ' '.join(low)))
    if seen & {'if','when','provided','pending','assuming','once','while','subject',
               'depending','conditional','requires','approved','approval','otherwise-if'}:
        # A bare fallback introduction is the only conditional form we interpret.
        if not fallback:
            raise Clarify("Conditional statement")

    if op!='query' and (seen & {'not','never','cannot','stop','except','ignore'} or
                        ('no' in seen and not fallback)):
        raise Clarify("Negative instruction")
    if seen & {'never','cannot','no'} and op=='query':
        raise Clarify('Ambiguous query')
    if op!='query' and 'and' in seen:
        raise Clarify('Use one instruction per sentence')
    if seen & {'it','them','there','here','him','her','those','these'} and op!='query':
        raise Clarify('Use explicit names')
    def field(role):
        return [x['word'] for x in words if x['role']==role]
    days = [w.lower() for w in field('day')]
    if days!=[w for w in low if w in DAYS] or len(days)>1:
        raise Clarify("Time scope is unclear")
    if days and op not in ('assign','default','query'):
        raise Clarify("Unsupported temporary change")
    day = days[0] if days else 'any'
    names = field('destination')
    if (len(names) != int(op in ('assign','default')) or
            any(n.lower() in VAGUE|DAYS or not n[0].isupper() for n in names)):
        raise Clarify('Expected a single explicit place name for an assignment')
    tags = tuple(label(w) for w in field('label'))
    excluded = tuple(label(w) for w in field('excluded'))
    if any(t in VAGUE for t in tags+excluded):
        raise Clarify('Vague category')
    if op=='query':
        if day=='any' or len(tags) not in (1,2) or len(set(tags))!=len(tags):
            raise Clarify('Expected a day and one or two distinct labels')
        if len(excluded)!=low.count('not') or len(excluded)>1 or set(tags)&set(excluded):
            raise Clarify('Unresolved exclusion')
        if excluded and (len(tags)!=1 or low.index('not')>=next(i for i,w in enumerate(words) if w['role']=='excluded')):
            raise Clarify('Unresolved negation')
        if 'and' in seen and len(tags)+len(excluded)<2:
            raise Clarify('Missing category')
        return day,tags
    if excluded or len(tags)!=int(op not in ('default','reset')):
        raise Clarify('Invalid category count')
    if op in ('default','reset') and not seen & {'default','fallback','usual','normally','matches','applies','other','unmatched','else','otherwise','rest','standard'}:
        raise Clarify('No fallback evidence')
    if op in ('withdraw','reset') and not seen & {'withdraw','withdrawn','cancel','cancelled','canceled','remove','revoke','revoked','delete','forget','drop','clear','void'}:
        raise Clarify('No cancellation evidence')
    if op=='prefer' and not seen & {'priority','prioritise','prioritize','first','precedence','wins','prefer','overrides','outranks','beats'}:
        raise Clarify('No priority evidence')
    key = tags[0] if tags else '*'
    if op in ('assign','default'):
        return ('set',key,names[0],day)
    return ('prefer' if op=='prefer' else 'withdraw',key)


if __name__=='__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder',type=Path)
    ap.add_argument('rules')
    ap.add_argument('question')
    a = ap.parse_args()
    print(json.dumps(Reader(a.folder).predict(a.rules,a.question),indent=2))
