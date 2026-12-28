"""Pure, single-utterance simulator. The existing event is never mutated."""
import re

DAY=('today','tomorrow')
TIME=r'(?:[01][0-9]|2[0-3]):[0-5][0-9]'


def validate(slot):
    if (not isinstance(slot,(list,tuple)) or len(slot)!=2 or slot[0] not in DAY
            or not re.fullmatch(TIME,slot[1]) or slot[1]>'23:30'):
        raise ValueError('Expected a day and a 24-hour clock ending by 23:30')


def project(original,intent,action,target):
    validate(original)
    out=dict(confirmed=list(original),pending=None,hypothetical=None)
    if intent=='clarify' and action is None:
        return out
    if target is not None:
        validate(target)
    if action=='keep':
        after=list(original)
    elif action=='cancel' and target is None:
        after=None
    elif action=='move' and target is not None:
        after=list(target)
    else:
        raise ValueError('Action and time fields disagree')
    if intent=='fact':
        out['confirmed']=after
    elif intent in ('request','possible'):
        out['pending' if intent=='request' else 'hypothetical']=dict(action=action,after=after)
    else:
        raise ValueError('Unknown intent')
    return out
