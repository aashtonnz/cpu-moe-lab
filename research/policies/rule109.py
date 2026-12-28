"""Closed five-variable language. Model text is data, never host code."""
import hashlib,itertools,json,os,re
from pathlib import Path

ABC='ABCDE'
WORLDS=[''.join(x) for x in itertools.product('01',repeat=5)]
ALL=(1<<32)-1
VAR={a:sum(1<<j for j,w in enumerate(WORLDS) if w[i]=='1') for i,a in enumerate(ABC)}
def digest(data):
    return hashlib.sha256(data).hexdigest()

def parse(s):
    if not isinstance(s,str) or not 0<len(s)<=240 or re.search(r'[^ABCDE!&|() \n\r\t]',s):
        raise ValueError('alphabet')
    it=iter(s.split())
    toks=iter(''.join(it))
    t=next(toks,'')
    def pop():
        nonlocal t
        token=t
        t=next(toks,'')
        return token
    def atom(d):
        if d>24:
            raise ValueError('nesting')
        v=pop()
        if v in VAR:
            return VAR[v]
        if v=='!':
            return ALL ^ atom(d+1)
        if v=='(':
            x=either(d+1)
            if pop()!=')':
                raise ValueError('brackets')
            return x
        raise ValueError('operand')
    def both(d):
        x=atom(d)
        while t=='&':
            pop()
            x=x & atom(d)
        return x
    def either(d):
        x=both(d)
        while t=='|':
            pop()
            x=x | both(d)
        return x
    result=either(0)
    if t:
        raise ValueError('suffix')
    return result

def verdict(table,case):
    if not isinstance(case,str) or not re.fullmatch('[01?]{5}',case):
        raise ValueError('case')
    if table is None:
        return 'INVALID'
    if type(table)!=int or not 0<=table<=ALL:
        raise ValueError('table')
    possible=ALL
    for k,c in zip(ABC,case):
        if c=='1':
            possible &= VAR[k]
        elif c=='0':
            possible &= ALL^VAR[k]
    yes=possible&table
    return 'N' if not yes else 'Y' if yes==possible else 'U'

def intro(doc,v):
    return ('\n'.join(a+' = '+f for a,f in zip(ABC,doc['facts'],strict=True))
            +'\nPolicy: '+doc['rules'][v]+'\nDecision: '+doc['question'])

def chat(s):
    return ('<|im_start|>user\n'+s+'<|im_end|>\n<|im_start|>assistant\n').encode()

def compile_prompt(policy):
    return chat('Convert this policy to one Boolean expression that is true exactly when the decision is YES. '
                'Use only A B C D E for the five facts, ! for NOT, & for AND, | for OR, and parentheses. '
                'Precedence is ! then & then |. Return only the expression, no explanation or code fences.\n'+policy)

def direct_prompt(policy,case):
    return chat('Apply this policy. Reply only Y for yes, N for no, or U for unknown. '
                '1 means true, 0 false, ? missing. If both answers are possible depending on missing facts reply U. '
                'Otherwise give the definite answer.\n'+policy+'\nCase: '+' '.join(k+'='+x for k,x in zip(ABC,case,strict=True)))

class Memory:
    def __init__(self,path,identity):
        self.path=Path(path)
        self.identity=identity
    def lookup(self,policy,case,ask):
        prompt=compile_prompt(policy)
        key=digest(self.identity.encode()+b'\0'+prompt)
        path=self.path/(key+'.json')
        call=None
        if not path.exists():
            call=ask(prompt)
            try:
                table=parse(bytes.fromhex(call['hex']).decode()) if call['stop']=='end' else None
            except ValueError:
                table=None
            obj={'key':key,'table':table}
            stage=path.with_suffix('.tmp')
            with stage.open('x') as file:
                json.dump(obj,file)
                file.flush()
                os.fsync(file.fileno())
            os.replace(stage,path)
        item=json.loads(path.read_text())
        if item['key']!=key:
            raise ValueError('wrong rule')
        return verdict(item['table'],case),call,key
