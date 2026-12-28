"""Score one final line. The helper path must also match its reference operation."""
from decimal import Decimal
import re


def final(text):
    s=text.strip().splitlines()
    if not s:
        return ''
    value=re.sub(r'^(?:final(?: answer)?|answer)\s*[:=]\s*','',s[-1].strip(),flags=re.I)
    return value.strip().strip('*').strip().removesuffix('.').strip().casefold()


def right(row,text):
    s=final(text)
    if not s:
        return False
    if row['group']=='math':
        return bool(re.fullmatch(r'[+-]?(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?',s)) and (
            Decimal(s.replace(',',''))==Decimal(row['answers'][0]))
    return s in {final(x) for x in row['answers']}


def grade(row,call,is_helper):
    valid=call['stop'] in ('helper','eog') and bool(final(call['text']))
    match=valid and right(row,call['text'])
    op_ok=not is_helper or (row['op'] is not None and row['op']==call['op'])
    ok=match and op_ok
    unknown=valid and final(call['text'])=='unknown'
    return dict(ok=ok,answer_ok=match,op_ok=op_ok,unknown=unknown,invalid=not valid,
                wrong=valid and not ok and not unknown,unnecessary=unknown and row['answers']!=['UNKNOWN'],
                unsupported=is_helper and row['op'] is None)
