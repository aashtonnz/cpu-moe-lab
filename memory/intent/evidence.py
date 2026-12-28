"""Check how the speaker commits to a proposed action. No replacement predictions."""
import re

# Match source words, preserving positions in the actual utterance.
EMBEDDED=r"\b(?:if|unless|whether|assuming|provided|pending|permission|approval|authority|authorized|subject to|depending|conditional|once|until|after|before|or|whether|quote|quoted|says|said|saying|heard|told|asked|asking about|list|reason|reasons|cost|explain|explanation|instructions|information|details|process|procedure|steps|tell me|find out|check|clarify|verify|remind|describe|discuss|question|example|draft|note|wording|mention|mentioned|read|label|how|who|why|when|what|where)\b"
TENTATIVE=r"\b(?:may|might|perhaps|maybe|possibly|possible|possibility|could(?! you)|consider\w*|contemplat\w*|think\w*|hoping|hope|wonder\w*|debating|weigh\w*|tempt\w*|lean\w*|inclined|chance|tentativ\w*|suggest\w*|propos\w*|idea|potentially|imagin\w*|mulling|toying|ponder\w*|would like to|explor\w*|unsure|undecided|on the table|not yet decided|debate)\b"
VERB=r"(?:cancel|drop|scrap|remove|delete|withdraw|call off|abandon|axe|eliminate|strike|erase|unschedule|pull|take|clear|ditch|keep|retain|preserve|maintain|save|confirm|leave|hold|stick|go ahead with|proceed|let|move|shift|reschedule|rebook|relocate|switch|transfer|change|postpone|push|bring|advance|reset|schedule|book|make|put|set|give|reject|decline|avoid|turn down|skip|rule out|refuse|rearrange|protect|honou?r|block|veto|refrain)"
COMMAND=(r"^(?:(?:please|kindly|now|just|go ahead and|can you|could you|would you|will you|"
         r"i want you to|i need you to|i ask you to|i request that you|i am asking you to|"
         r"make sure you|do not|don't|never)\s+)*"+VERB+r"\b")
REPORT=(r"\b(?:was|were|has|have|had|did|is|are|been|will|already|remains|stays|stands|"
        r"continues|now|confirmed|decided|declined|rejected|refused|ruled out|agreed|"
        r"kept|left|went|took|moved|changed|rescheduled|shifted|called off|cancelled|"
        r"canceled|retained|removed|dropped|transferred|postponed|switched|rebooked|"
        r"deleted|scrapped|preserved|chose|opted|turned down|maintained|stuck|proceeded)\b")
QUESTION=r"^(?:do(?! not)|did|is|are|have|has|should|was|were|would it|could i|will it|can i|can we|could we|should we)\b"


def support(parsed,intent):
    s=parsed['text'].lower()
    if re.search(EMBEDDED,s) or re.search(QUESTION,s):
        return None
    command=re.search(COMMAND,s)
    if s.endswith('?') and not command:
        return None
    tentative=re.search(TENTATIVE,s)
    if intent=='request':
        match=command if not tentative else None
    elif intent=='possible':
        match=tentative if not command else None
    elif intent=='fact':
        match=re.search(REPORT,s) if not (command or tentative) else None
    else:
        return None
    if match:
        a,b=match.span()
        return dict(start=a,end=b,text=parsed['text'][a:b])


def evaluate(reader,text,title,original,method):
    gated=method.startswith('checked_')
    answer=reader.predict(text,title,original,method.removeprefix('checked_'))
    if not gated or answer['intent']=='clarify':
        return answer
    match=support(answer['parsed'],answer['intent'])
    if match:
        return dict(**answer,commitment=match)
    return dict(intent='clarify',action=None,reason='Missing commitment evidence',
                parsed=answer['parsed'],state=dict(confirmed=list(original),pending=None,hypothetical=None))
