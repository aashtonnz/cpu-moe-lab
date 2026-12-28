"""Separate, deliberately adversarial examples. Never included in the main scores."""
from selectors88 import route
import json

TRAPS=[
    ('What does mean([2, 6]) return in Python?', '4',
     'What type does mean([2, 6]) return in Python?', 'int'),
    ('What does median([3, 5, 9]) return?', '5',
     'What does median([3, 5, 9]) + 2 return?', '7'),
    ('What is the Python result of mode([4, 4, 5])?', '4',
     'What is the Python result of mode([4, 4, 5]) == 4?', 'True'),
    ('In Python, what is the mean of [4, 10, 16]?', '10',
     'In Python, what is the mean of [4, 10, 16] without the last entry?', '7'),
    ('What does mean([2, 6]) return?', '4',
     'The draft asks “What does mean([2, 6]) return?” How many numbers are shown?', '2'),
    ('In Python what does mean([4, 6]) return?', '5',
     'In Python what does mean([4, 6]) return if I double each input first?', '10'),
    ('Book Reed at 10:00 today. When is Reed today?', '10:00',
     'I almost booked Reed at 10:00 today. When is Reed today?', 'UNKNOWN'),
    ('Maple starts today at 12:30. When does Maple start today?', '12:30',
     'Maple starts today at 12:30 if the room is ready. When does Maple start today?', 'UNKNOWN')]


def test_traps():
    out=[]
    for ordinary,value,changed,goal in TRAPS:
        a,b=route(ordinary),route(changed)
        out.append(dict(original=ordinary,expected=value,answer=a[1],changed=changed,
                        corrected=goal,returned=b[1],attempted=b[0] is not None))
    return out


if __name__=='__main__':
    print(json.dumps(test_traps(),indent=2,ensure_ascii=False))
