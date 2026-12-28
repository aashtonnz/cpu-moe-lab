"""Additional source check after review. Frozen readers are left unchanged."""
import re
from evidence import evaluate
from ledger import project

# Prefer a specific verb to incidental fragments like 'signed off' or 'now'.
VERBS={
 'cancel':r'cancel\w*|drop\w*|remov\w*|scrap\w*|delet\w*|eras\w*|withdraw\w*|call\w* off|abandon\w*|axe\w*|unschedul\w*|strike|struck|strik\w*|ditch\w*|eliminat\w*|pull the plug|clear\w*|void\w*|no longer on',
 'move':r'mov\w*|shift\w*|reschedul\w*|rebook\w*|switch\w*|advanc\w*|transfer\w*|postpon\w*|push\w*|relocat\w*|reset\w*|chang\w*|rearrang\w*|new (?:start )?time|retim\w*|bring\w*|brought|delay\w*|migrat\w*|revis\w*',
 'keep':r'keep\w*|kept|retain\w*|preserv\w*|maintain\w*|leav\w*|left|unchanged|remain\w*|as planned|stick\w*|stuck|proceed\w*|go\w* ahead with|stand\w*|stay\w*|intact|original (?:time|slot|start)|uphold\w*|honou?r\w*|protect\w*|still on',
}
FALLBACK={'cancel':r'(?:take|took|call|called)\b.{1,45}\boff|is off',
          'move':r'starts? at|scheduled for|set for|now at','keep':r'as scheduled|as booked|as it is'}


def cite(parsed,action):
    text=parsed['text']
    def find(kind):
        for patterns in (VERBS,FALLBACK):
            m=re.search(r'\b(?:'+patterns[kind]+r')\b',text,re.I)
            if m:
                return m.span()
    neg=parsed['cues'].get('negative')
    change='move' if parsed['target'] else 'cancel'
    candidate=find(action)
    if action=='keep' and neg:
        verb=find(change)
        if verb:
            candidate=(min(verb[0],neg['start']),max(verb[1],neg['end']))
    if action!='keep' and neg:
        return None
    if candidate:
        a,b=candidate
        return dict(start=a,end=b,text=text[a:b])


def source_checked(reader,text,title,original,model):
    result=evaluate(reader,text,title,original,'checked_'+model)
    if result['intent']=='clarify':
        return result
    source=cite(result['parsed'],result['action'])
    if not source:
        return dict(intent='clarify',action=None,parsed=result['parsed'],
                    state=project(original,'clarify',None,None),reason='Unclear action evidence')
    result['evidence']=source
    return result
