"""Single-session routing memory. Days are relative to the same session origin."""
from dataclasses import dataclass
import re

DAYS = ('today', 'tomorrow')
WORD = r'[A-Za-z]+(?:-[A-Za-z]+)*'


def atom(value):
    return isinstance(value, str) and re.fullmatch(WORD, value) is not None


def valid_label(label):
    return atom(label) and label == label.lower()


def validate(event):
    if not isinstance(event, tuple) or len(event) < 2:
        raise ValueError("Expected an event tuple")
    kind, label, *fields = event
    if not valid_label(label) and label != '*':
        raise ValueError("Invalid label")
    if kind == 'set' and len(fields) == 2:
        dest, day = fields
        if atom(dest) and dest.upper() not in ('UNKNOWN', 'CLARIFY') and day in (*DAYS, 'any'):
            return
    elif kind in ('prefer','withdraw') and not fields:
        if label != '*' or kind == 'withdraw':
            return
    raise ValueError("Invalid event")


@dataclass(frozen=True)
class Decision:
    answer: str
    reason: str
    support: tuple
    priority_id: int | None
    trace: tuple


@dataclass(frozen=True)
class Memory:
    events: tuple = ()

    def __post_init__(self):
        if not isinstance(self.events, tuple):
            raise ValueError("Use a tuple of immutable events")
        for event in self.events:
            validate(event)

    def extend(self, *events):
        return Memory(self.events + events)

    def decide(self, day, labels):
        if day not in DAYS or not isinstance(labels, (list,tuple)) or not labels:
            raise ValueError("Expected a day and positive labels")
        if not all(valid_label(label) for label in labels):
            raise ValueError("Invalid query label")
        active = {}
        preferred = None
        declared = None
        trace = []
        for i, event in enumerate(self.events, 1):
            kind, label, *fields = event
            if kind == 'prefer':
                if declared:
                    trace[declared-1] = "superseded priority"
                preferred, declared = label, i
                trace.append("priority unused")
            elif label != '*' and label not in labels:
                trace.append("unrelated")
            elif kind == 'withdraw':
                if label in active:
                    trace[active.pop(label)[0]-1] = "withdrawn"
                trace.append("withdrawal")
            elif fields[1] not in (day, 'any'):
                trace.append("outside day")
            else:
                if label in active:
                    trace[active[label][0]-1] = "replaced"
                active[label] = (i, fields[0])
                trace.append("candidate")
        if '*' in active and len(active) > 1:
            trace[active.pop('*')[0]-1] = "fallback unused"
        priority_id = None
        if preferred in active and len(active) > 1:
            for label,(i, _) in active.items():
                if label != preferred:
                    trace[i-1] = "lower priority"
            active = {preferred: active[preferred]}
            priority_id = declared
            trace[declared-1] = "priority used"
        survivors = tuple(sorted(active.values()))
        support = tuple(i for i,_ in survivors)
        if not survivors:
            return Decision('UNKNOWN', 'no match', (), None, tuple(trace))
        conflict = len({v.casefold() for _,v in survivors}) > 1
        for i in support:
            trace[i-1] = "conflict" if conflict else "selected"
        if conflict:
            return Decision('UNKNOWN', 'conflict', support, None, tuple(trace))
        reason = 'fallback' if '*' in active else 'priority' if priority_id else 'match'
        return Decision(survivors[-1][1], reason, support, priority_id, tuple(trace))
