"""An adapter for existing, read-only operations. No gold or task metadata here."""
import re
from compare import tool,FUNCS
from schedule import decide

CALL=re.compile(r'\b([a-zA-Z_]+)\((?:\[[0-9, .-]+\]|[0-9, .-]+)\)')
LIST=re.compile(r'\[\d{1,4}(?:, *\d{1,4}){2,12}\]')
BLOCK=re.compile(r'["“”`]|\b(?:never|not|might|possibly|if approved|unless|or|suggested|example|replaced|mentioned|inputs|appears)\b',re.I)
NAMES={'A':'mean','M':'median','F':'mode'}
CUES={'A':r'\b(?:mean|average)\b','M':r'\bmedian\b','F':r'\bmode\b'}


def candidates(text):
    if len(text)>2048 or BLOCK.search(text):
        return {}
    if re.search(r'\b\d\d:\d\d\b',text) and re.search(r'\b(today|tomorrow)\b',text,re.I):
        rules,sep,q=text.rpartition('. ')
        if sep and q:
            return {'C':(rules,q)}
    if '(' in text or ')' in text:
        hits=list(CALL.finditer(text))
        if (text.count('(')==text.count(')')==len(hits)==1 and hits[0][1] in FUNCS
                and len(hits[0][0])<=150 and re.search(r'\b(python|give|return|result|output)\b',text,re.I)):
            return {'P':hits[0][0]}
        return {}
    hits=LIST.findall(text)
    if len(hits)==1 and 'python' in text.lower() and not re.search(r'\d',text.replace(hits[0],'')):
        return {k:fn+'('+hits[0]+')' for k,fn in NAMES.items()}
    return {}


def route(text,proposal=None):
    options=candidates(text)
    if proposal is None:
        matches=[k for k in options if k not in CUES or re.search(CUES[k],text,re.I)]
        proposal=matches[0] if len(matches)==1 else 'N'
    if proposal not in options:
        return None,None
    args=options[proposal]
    if proposal=='C':
        answer=tool(['\n\n'+args[0],args[1]])
    else:
        answer=tool(['\n>>> '+args])
    return proposal,answer


def supplied(op):
    if isinstance(op,list):
        return decide(*op)['answer']
    if isinstance(op,str):
        return tool(['\n>>> '+op])
    return None
