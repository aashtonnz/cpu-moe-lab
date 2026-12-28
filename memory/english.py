"""Small explicit grammar. Reject an entire request if a clause is unsupported."""
import re
from engine import Memory, WORD


class Clarify(ValueError):
    pass


LABEL = rf'({WORD})(?: (?:parcels?|items?|requests?))?'
NAME = rf'({WORD})'
DAY = r'(today|tomorrow)'


def match(pattern, text):
    return re.fullmatch(pattern, text.strip(), re.I | re.ASCII)


def label(text):
    text = text.lower()
    if text in {'default','fallback','rule','instruction','priority','the','it','them','that',
                'this','these','those','both','a','an','instead','not','no','except','unless','never','only','all','any','and','or',
                'today','tomorrow','yesterday','always','everything','nothing','else'}:
        raise Clarify("Expected a category")
    return 'return' if text == 'returns' else text


def one(sentence):
    m = match(rf'(?:default to|(?:my |the )?default(?: delivery address| destination)? is|'
              rf'the usual destination is|send everything else to|(?:anything unmatched|everything else) goes to) {NAME}',
              sentence)
    if m:
        return [('set','*',m[1],'any')]
    m = match(rf'(?:withdraw|cancel|revoke|remove) (?:the )?(?:(?:rule|instruction) for )?'
              rf'{LABEL}(?: rule| instruction)?', sentence)
    if m:
        return [('withdraw','*' if m[1].lower() == 'default' else label(m[1]))]
    m = match(rf'(?:correction, )?{LABEL} (?:always |now )?(?:takes? priority|comes? first)',sentence)
    if m:
        return [('prefer',label(m[1]))]

    when = 'any'
    sentence = re.sub(r'^normally, ', '', sentence, flags=re.I)
    sentence = re.sub(r' instead$', '', sentence, flags=re.I)
    m = match(rf'(?:(?:just )?for )?{DAY}(?: only)?, (.+)', sentence)
    if m:
        when, sentence = m[1].lower(), m[2]
    else:
        m = match(rf'(.+?) (?:just for {DAY}|{DAY} only)', sentence)
        if m:
            when, sentence = (m[2] or m[3]).lower(), m[1]
    sentence = re.sub(r'^from now on, ', '', sentence, flags=re.I)
    m = match(rf'(?:i )?use {NAME} for {LABEL}(?: and {NAME} for {LABEL})?', sentence)
    if m:
        events = [('set',label(m[2]),m[1],when)]
        if m[3]:
            events.append(('set',label(m[4]),m[3],when))
        return events
    m = match(rf'(?:send|route|take|deliver) {LABEL} to {NAME}(?: and {LABEL} to {NAME})?', sentence)
    if m:
        events = [('set',label(m[1]),m[2],when)]
        if m[3]:
            events.append(('set',label(m[3]),m[4],when))
        return events
    m = match(rf'{LABEL} and {LABEL} both go to {NAME}', sentence)
    if m:
        return [('set',label(x),m[3],when) for x in (m[1],m[2])]
    m = match(rf'{LABEL} (?:normally )?(?:goes to|go to|is bound for) {NAME}'
              rf'(?: and {LABEL} (?:goes|go) to {NAME})?', sentence)
    if m:
        events = [('set',label(m[1]),m[2],when)]
        if m[3]:
            events.append(('set',label(m[3]),m[4],when))
        return events
    raise Clarify("Unsupported instruction")


def normalize(text):
    if not isinstance(text, str) or not text.strip() or len(text) > 8192:
        raise Clarify("Expected a short text")
    return ' '.join(text.split())


def ingest(text, memory=None):
    sentences = normalize(text).removesuffix('.').split('.')
    existing = memory or Memory()
    known = {e[1] for e in existing.events if e[0] == 'set'}
    previous = []
    events = []
    for sentence in sentences:
        sentence = sentence.strip()
        # Resolve "them" only inside the same message, after one explicit category.
        if re.search(r'\b(?:send|route|take|deliver) them to ', sentence, re.I):
            if len(previous) != 1 or previous[0][0] != 'set' or previous[0][1] == '*':
                raise Clarify("Ambiguous reference")
            sentence = re.sub(r'\bthem(?= to )', previous[0][1], sentence, flags=re.I)
        previous = one(sentence)
        for event in previous:
            if event[0] == 'set':
                if event[2].casefold() in {'it','them','there','here','me','us','him','her',
                                            'you','this','that','those','these','elsewhere'}:
                    raise Clarify("Expected a named destination")
                known.add(event[1])
            if event[0] == 'withdraw' and event[1] not in known:
                raise Clarify("Unknown withdrawal")
            events.append(event)
    try:
        return existing.extend(*events)
    except ValueError as exc:
        raise Clarify("Invalid assignment") from exc


def categories(text):
    text = re.sub(r'^(?:a |an |the )?', '', text, flags=re.I)
    text = re.sub(r'^(?:parcel|request|item) (?:marked|labelled|tagged) (?:both )?', '', text, flags=re.I)
    if match(rf'{WORD} {WORD} (?:parcel|request|item)', text):
        first, second, _ = text.split()
        return label(first), label(second)
    terms = re.split(' and ', text, flags=re.I)
    tags = [match(LABEL, term) for term in terms]
    if not all(tags):
        raise Clarify("Unsupported category")
    return tuple(label(tag[1]) for tag in tags)


def parse_question(text):
    text = normalize(text).removesuffix('?').replace("’", "'")
    m = match(rf"where (?:should|does) {DAY}'s (.+) go", text)
    if m:
        return m[1].lower(), categories(m[2])
    m = match(rf'where (?:(?:should|does|do) (.+) go|(?:do|should) i send (.+)) {DAY}', text)
    if m:
        return m[3].lower(), categories(m[1] or m[2])
    m = match(rf'{DAY}, where (?:do|should) i send (.+)', text)
    if m:
        return m[1].lower(), categories(m[2])
    m = match(rf'{DAY} i have an? {LABEL} that is (not|also) an? {LABEL}'
              r'\. give only the destination city\.', text)
    if m:
        base, extra = label(m[2]), label(m[4])
        if m[3].lower() == 'not' and base == extra:
            raise Clarify("Conflicting labels")
        return m[1].lower(), (base,extra) if m[3].lower() == 'also' else (base,)
    raise Clarify("Unsupported question")


def read(text, question):
    memory = ingest(text)
    day, labels = parse_question(question)
    return memory, day, labels


def answer(text, question):
    memory, day, labels = read(text, question)
    return memory.decide(day, labels)


if __name__ == '__main__':
    import argparse
    import json
    from dataclasses import asdict
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rules")
    parser.add_argument("question")
    args = parser.parse_args()
    try:
        m, day, labels = read(args.rules, args.question)
        print(json.dumps(dict(day=day, labels=labels, events=m.events,
                              **asdict(m.decide(day, labels))), indent=2))
    except Clarify as ex:
        print(json.dumps(dict(answer='CLARIFY', reason=str(ex))))
