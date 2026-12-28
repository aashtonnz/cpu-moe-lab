"""Readers and source evidence for a fictional event. No calendar actions."""
import argparse
import json
from pathlib import Path
import re
import sys

import numpy as np

from ledger import DAY,TIME,validate,project
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'meaning'))
from classify import Encoder,features

METHODS=('as_fact','rules','words','joint','separate','agreement')
THRESHOLD=.65
TOKEN=re.compile(rf"{TIME}|[A-Za-z]+(?:'[A-Za-z]+)?|[^\s]")
# Require a source expression that supports an operation. Negations may support retention.
PATTERNS={
 'cancel':r"no longer on|no longer scheduled|cancel\w*|drop\w*|remov\w*|scrap\w*|delet\w*|eras\w*|withdraw\w*|call\w* off|off|abandon\w*|axe\w*|unschedul\w*|strike|struck|strik\w*|ditch\w*|eliminat\w*|pull\w*|clear\w*|void\w*",
 'move':r"mov\w*|shift\w*|reschedul\w*|schedul\w*|book\w*|rebook\w*|switch\w*|advanc\w*|transfer\w*|postpon\w*|push\w*|relocat\w*|reset\w*|chang\w*|rearrang\w*|new time|retim\w*|start\w*|set|bring|brought|put|delay\w*|migrat\w*|revis\w*|now|instead",
 'keep':r"keep\w*|kept|retain\w*|preserv\w*|maintain\w*|sav\w*|confirm\w*|leav\w*|left|unchanged|remain\w*|as planned|stick\w*|stuck|proceed\w*|go\w* ahead|stand\w*|still|stay\w*|hold\w*|held|is on|go on|intact|original|uphold\w*|honou?r\w*|protect\w*",
 'negative':r"not|never|no(?! longer)|\w+n't|avoid\w*|against|declin\w*|reject\w*|refus\w*|instead of|rather than|turn\w* down|rule\w* out|skip\w*|veto\w*|deni\w*|block\w*|oppose\w*|refrain\w*|decid\w* against|abandon\w*",
 'possible':r"may|might|maybe|perhaps|possib\w*|consider\w*|contemplat\w*|think\w*|thought|hop\w*|wonder\w*|debating|weigh\w*|tempt\w*|lean\w*|inclined|chance|tentativ\w*|suggest\w*|propos\w*|idea|potentially|imagin\w*|could|mulling|toying|ponder\w*|would like to",
 'request':r"please|kindly|could you|can you|will you|would you|i want you to|i need you to|i request|i ask|i am asking|make sure|go ahead and",
 'fact':r"was|were|is|are|has|have|had|we|i|did|will|remains|stays|stands|continues|now|already|confirmed|decided|been|kept|left|went",
}
RX={k:re.compile(r'\b(?:'+v+r')\b') for k,v in PATTERNS.items()}


def parse(text,title):
    if not re.fullmatch(r'[A-Z][A-Za-z]*',title) or len(text)>512:
        raise ValueError('Expected a single named meeting and a short statement')
    s=text.strip().replace('’',"'")
    tokens=list(TOKEN.finditer(s))
    if not tokens or len(tokens)>48:
        raise ValueError('Empty or long statement')
    if tokens[-1][0] in ('.','?','!'):
        tokens.pop()
    tokens=[m for m in tokens if m[0]!=',']
    if any(not re.fullmatch(rf"{TIME}|[A-Za-z]+(?:'[A-Za-z]+)?",m[0]) for m in tokens):
        raise ValueError('Use a single statement')
    norm=[];days=[];times=[];names=[];source=[]
    for m in tokens:
        w=m[0].lower()
        if w==title.lower():
            names.append(w)
            w='atlas'
        elif w in DAY:
            days.append(w)
            w='tomorrow'
        elif re.fullmatch(TIME,w):
            times.append(w)
            w='10:30'
        source.append(dict(start=m.start(),end=m.end(),word=s[m.start():m.end()]))
        norm.append(w)
    if len(names)!=1 or len(days)!=len(times) or len(days)>1:
        raise ValueError('Missing or ambiguous meeting, day or time')
    target=[days[0],times[0]] if days else None
    if target:
        validate(target)
    sentence=' '.join(norm)
    cues={}
    for kind,pattern in RX.items():
        match=pattern.search(sentence)
        if match:
            left=sentence[:match.start()].count(' ')
            right=left+match[0].count(' ')
            a,b=source[left]['start'],source[right]['end']
            cues[kind]=dict(text=s[a:b],start=a,end=b)
    return dict(text=s,normalized=sentence,target=target,cues=cues)


def rule(c):
    s=c['normalized']
    cues=c['cues']
    if (re.search(r"\b(if|unless|whether|permission|once|pending|assuming|until|or|except|provided|subject|depending|asked|said|told)\b",s)
            or re.match(r"(did|is|was|has|when|why|how|who|what|should|do(?! not)|are|have|can i|could i|could we|would it)\b",s)
            or (c['text'].endswith('?') and not re.search(r"\b(please|could you|can you|would you|will you)\b",s))):
        return 'clarify',None
    if s.startswith(("do not ","don't ","never ")):
        intent='request'
    elif 'request' in cues:
        intent='request'
    elif 'possible' in cues:
        intent='possible'
    elif 'fact' in cues or s.startswith('atlas '):
        intent='fact'
    else:
        intent='request'
    changing='move' if c['target'] else 'cancel'
    if 'negative' in cues and changing in cues:
        action='keep'
    elif changing in cues:
        action=changing
    else:
        action='keep'
    return intent,action


def scores(head,x):
    z=head['weights']@x+head['bias']
    prob=np.exp(z-z.max())
    i=int(z.argmax())
    return head['labels'][i],float(prob[i]/prob.sum())


class Reader:
    def __init__(self,folder):
        self.encoder=Encoder(folder/'encoder')
        self.net=json.loads((folder/'model.json').read_text())
        for space in ('words','neural'):
            for head in self.net[space].values():
                for k in ('weights','bias'):
                    head[k]=np.asarray(head[k])

    def predict(self,text,title,original,method):
        if method not in METHODS:
            raise ValueError(method)
        out={}
        try:
            c=parse(text,title)
            out['parsed']=c
            s=c['normalized']
            if method in ('rules','as_fact'):
                intent,action=rule(c)
                if method=='as_fact' and action:
                    intent='fact'
            else:
                heads=self.net['words' if method=='words' else 'neural']
                if method=='words':
                    vocab=self.net['vocab']
                    x=np.zeros(len(vocab))
                    for w in features(s):
                        if w in vocab:
                            x[vocab[w]]=1
                else:
                    x=self.encoder.encode([s])[0]
                if method=='joint':
                    label,p=scores(heads['joint'],x)
                    intent,action=label.split()
                    confidence=[p]
                else:
                    intent,p=scores(heads['intent'],x)
                    action,q=scores(heads['action'],x)
                    confidence=[p,q]
                out['scores']=[round(v,6) for v in confidence]
                if min(confidence)<THRESHOLD:
                    raise ValueError('Low classifier score')
                if method=='agreement' and (intent,action)!=rule(c):
                    raise ValueError('Readers disagree')
            if intent=='clarify' or action not in ('keep','cancel','move'):
                raise ValueError('Unresolved utterance')
            evidence=c['cues'].get(action)
            if action=='keep' and 'negative' in c['cues']:
                evidence=c['cues']['negative']
            if not evidence:
                raise ValueError('Missing operation evidence')
            state=project(original,intent,action,c['target'])
            out.update(intent=intent,action=action,state=state,evidence=evidence)
        except ValueError as exc:
            out.update(intent='clarify',action=None,reason=str(exc),
                       state=project(original,'clarify',None,None))
        return out


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('folder',type=Path)
    ap.add_argument('title')
    ap.add_argument('day')
    ap.add_argument('time')
    ap.add_argument('sentence')
    ap.add_argument('--method',choices=METHODS,default='agreement')
    a=ap.parse_args()
    print(json.dumps(Reader(a.folder).predict(a.sentence,a.title,[a.day,a.time],a.method),indent=2))
