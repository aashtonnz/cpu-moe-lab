"""Synthetic clause supervision. Slots retain pointers to the original words."""
import random
import re

OPS = ('assign', 'default', 'withdraw', 'reset', 'prefer', 'query', 'reject')
TAGS = ('other', 'label', 'destination', 'day', 'excluded')
TOKEN = re.compile(r"[A-Za-z]+(?:-[A-Za-z]+)*(?:'[a-zA-Z]+)?|[^\sA-Za-z]")
MAX_WORDS = 28

# A and B are categories, D a destination, T a time and X a negated category.
PATTERNS = {
    'assign': [
        'send A to D', 'A goes to D', 'use D for A', 'my destination for A is D',
        'take A to D', 'I want A delivered to D', 'all A should be sent to D',
        'D handles A', 'A belongs in D', 'please forward A to D', 'A is assigned to D',
        'deliver A to D', 'move A to D', 'direct A to D', 'A should go to D',
        'send all A parcels to D', 'A must go to D', 'D is where A goes',
        'the address for A is D', 'for A use D', 'assign A to D', 'I use D for A',
        'route A items to D', 'A normally goes to D', 'D is the usual place for A',
        'put A in D', 'I send A to D', 'A gets sent to D', 'ship A to D',
        'when the label is A send it to D', 'A is routed to D', 'A go to D',
        'for A the destination is D', 'D takes A', 'A shipments go to D',
        'all A goes to D', 'route A to D', 'D is the destination for A',
        'make D the destination for A', 'A should be delivered to D',
        'the A rule points to D', 'A now goes to D', 'A will go to D',
        'switch A to D', 'for parcels marked A use D', 'instead send A to D',
    ],
    'default': [
        'default to D', 'the default destination is D', 'by default send everything to D',
        'everything else goes to D', 'send unmatched items to D', 'use D as the fallback',
        'use D by default', 'the usual destination is D', 'send all other parcels to D',
        'the fallback is D', 'otherwise send it to D', 'D is the default', 'normally use D',
        'if nothing matches use D', 'unmatched parcels go to D', 'the default is D',
        'D is the normal destination', 'in all other cases use D', 'default address is D',
        'the standard destination is D', 'route everything else to D', 'use D for everything else',
        'if no label matches send it to D', 'D handles the rest', 'otherwise use D',
        'send anything else to D', 'anything unmatched goes to D', 'my default delivery address is D',
    ],
    'withdraw': [
        f'{verb} {thing}' for verb in ('withdraw','remove','forget','cancel','revoke','drop','delete','clear')
        for thing in ('A', 'the A rule', 'the rule for A','the instruction for A',
                      'the A assignment','the previous A instruction','A routing')
    ] + ['the A rule is cancelled','A is withdrawn','stop routing A','the rule for A is revoked',
         'the assignment for A no longer applies','the A rule is void','I cancelled the rule for A'],
    'reset': [f'{v} {x}' for v in ('cancel','withdraw','clear','remove','drop','revoke','delete')
              for x in ('the default', 'the fallback', 'the default destination', 'the default rule')],
    'prefer': [
        'A takes priority', 'A always comes first', 'give A priority', 'prioritize A',
        'if labels conflict A wins', 'A takes precedence', 'A has the highest priority',
        'A overrides everything else', 'always prioritize A', 'put A first', 'A wins any tie',
        'A has priority', 'prefer A', 'the top priority is A', 'A comes first',
        'A outranks everything else', 'A wins', 'A is the priority', 'A take priority',
        'A has precedence', 'A beats all other labels', 'A is now the highest priority',
        'make A the top priority', 'A always take priority', 'A should take precedence',
    ],
    'query': [
        'where should S go T', 'where do I send S T', 'T where should I route S',
        'where does S go T', 'what is the destination for S T', 'where do S go T',
        'T where do I send S', 'where should I take S T', 'where is S going T',
        'T I have S where should it go', 'which destination for S T', 'where to for S T',
        'where should I ship S T', 'which place gets S T', 'where will S go T',
        'where is S sent T', 'where does S belong T', 'T where do S go',
        'T what is the destination for S', 'where would you send S T',
        'which destination should I use for S T', 'where to send S T',
        'where should I send S T', 'T where should S go', 'S is due T where should it go',
        'I have S T where do I take it', 'what address should I use for S T',
        'I need to send S T where does it go', 'which location takes S T',
        'where should a parcel marked S go T', 'T where does S go',
    ],
    'reject': [
        'do not send A to D', 'never send A to D', 'cancel it', 'send it to D',
        'use D for A unless it rains', 'A goes to D on Friday', 'send A to D or E',
        'A goes to D except T', 'only if approved send A to D', 'where should A go',
        'A does not go to D', 'I might send A to D', 'send A there', 'use D or E',
        'A is not the priority', 'ignore this', 'where should A or B go T',
        'T send A to D and B to E', 'send A to D from T', 'route all of them',
        'A could go to D', 'change that rule', 'where is my parcel', 'cancel the rule',
        'if the sun shines send A to D', 'A goes to D every other day', 'A takes priority over B',
        'send A to D and then to E', 'where did A go yesterday', 'keep it unchanged',
    ]
}
SUBJECTS = ['A','A','A parcels','an A item','a parcel marked A','items labelled A',
            'both A and B','A and B','A and B','a parcel marked both A and B',
            'A but not X','A and not X','an A parcel that is not X','A but not a X',
            'a parcel labelled A and B','an A parcel','an item with labels A and B']
WORDS = ('red blue fragile small steel metal lamps cards letters plants boxes cold local urgent '
         'books toys green returns glass paper express fruit gifts orders tools parcels electronics '
         'fresh east priority clothing new garden silver large frozen heavy medical art envelopes').split()
PLACES = 'Vega Oak Turin Grey Rowan Nelson York Lima Amber Grove Finn Hill Delft Bristol Tokyo Berlin'.split()


def training(seed=538, size=16000):
    r = random.Random(seed)
    kinds = 'assign assign assign default withdraw reset prefer query query query reject'.split()
    for _ in range(size):
        op = r.choice(kinds)
        template = r.choice(PATTERNS[op])
        if op == 'assign':
            kind = r.randrange(6)
            if kind < 2:
                template = r.choice(('T only ', 'for T only ', 'just for T ', 'T ', 'on T ')) + template
            elif kind < 4:
                template += r.choice((' T', ' for T', ' T only',' just for T',' for T only'))
            else:
                template = r.choice(('', 'normally ', 'from now on ', 'usually ')) + template
        if op == 'query':
            template = template.replace('S', r.choice(SUBJECTS))
        a,b = r.sample(WORDS,2)
        d,e = r.sample(PLACES,2)
        vals = dict(A=a, B=b, X=b, D=d, E=e, T=r.choice(('today','tomorrow')))
        tokens, tags = [], []
        for w in template.split():
            # Random omissions and filler train local context, without dropping annotated slots.
            if w not in vals and r.random()<0.03 and w not in ('not','never','only','no','unless'):
                continue
            tokens.append(vals.get(w,w))
            tags.append(dict(A=1,B=1,D=2,T=3,X=4).get(w,0))
        if r.random()<0.35:
            tokens[0] = tokens[0].capitalize()
        if op == 'reject':
            tags = [-100]*len(tags)
        yield tokens, tags, OPS.index(op)


def lexicon():
    words = {w.lower() for lines in [*PATTERNS.values(),SUBJECTS] for line in lines
             for w in line.split() if w not in ('A','B','S','D','T','X','E')}
    words.update('normally usually from on now just only today tomorrow please before after during always instead'.split())
    return {w:i+2 for i,w in enumerate(sorted(words))}
