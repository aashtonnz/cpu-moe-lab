"""Post-review restriction for simulated writes. No external calendar integration."""
import re
from ledger import project


def direct_report(parsed,action):
    # Match the entire normalized clause to bind completion to the operation.
    title=r'(?:(?:the|our|my) )?atlas(?: meeting| appointment| call| session)?'
    actor=r'(?:i|we|management|our team|the (?:host|organizer|organiser|team))'
    if action=='cancel':
        verb=r'(?:cancell?ed|removed|dropped|called off|deleted|scrapped)'
        tail=r'(?: from (?:the|my|our) (?:calendar|schedule|diary))?'
    elif action=='move':
        verb=r'(?:moved|rescheduled|shifted|postponed|rebooked|switched)'
        tail=r' (?:to|for) (?:tomorrow (?:at )?10:30|10:30 tomorrow)'
    else:
        return False
    adverb=r'(?:(?:just|officially|already) )?'
    active=rf'{actor} (?:(?:have|has) )?{adverb}{verb} {title}'
    passive=rf'{title} (?:was|is|has been) {adverb}{verb}'
    return bool(re.fullmatch(rf'(?:{active}|{passive}){tail}',parsed['normalized']))


def restrict(result,original):
    if (result['intent']=='fact' and result['action'] in ('move','cancel')
            and not direct_report(result['parsed'],result['action'])):
        return dict(intent='clarify',action=None,parsed=result['parsed'],
                    reason='No direct report of a completed change',
                    state=project(original,'clarify',None,None))
    return result
