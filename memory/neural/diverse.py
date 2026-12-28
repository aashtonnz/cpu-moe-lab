"""Generate short instructions compositionally. Examples from reviews are never loaded."""
import random
from corpus import OPS, TAGS, training as original, lexicon, WORDS, PLACES

VERBS = 'route send take ship forward deliver direct divert redirect carry move bring transport'.split()
NOUNS = 'parcels requests orders packages letters loads boxes items deliveries shipments goods'.split()
SINGULAR = 'parcel order request package item shipment delivery box'.split()
TIME = ['T','only T','for T only','T alone','just T','T only','for T','just for T','during T']
SUPPORT = """alone alone during earlier all entire by normally standing goes for sent be are is
destined tag to tagged labelled labeled bearing mark marked with carries has both also
and but not actually please correction update always default otherwise unmatched regular
generally ordinarily usually now use keep instead current previous old temporary rule
instructions routing assignment destination place depot address send recipients location
gets takes receive should choose handle go ship route label category where which what it
would shall will does should can could need must has do I we a an the is each every
when directed come first final give priority top priority prefer prioritize prioritise
ahead receives highest precedence pointed overrides other only normally anytime wins
ties takes beat priority cancel withdraw revoke clear remove forget discard drop rescind
ignore delete erase everything anything else fallback matches applies nothing generic
switch replaces sending going arrive otherwise only is override sorted bound processed
at labelled sent handled needed dispatch deliver please like return city collect delivery
handling make new mark applicable permanent takes wins contact active base normally
direction receive shall you belongs leads call heads name headed use keep route normally
start labels neither more do if alternative how tell me find turn latest goes put same
assigned routed sent treat chosen have during choose usual one time this only category
preferred location priority first special takes highest first new setting set goes comes
overrides normally dispatch regular prior before exclusively another place rest still
give first rule remove replaced use point update change change belongs has all listed
to standard item handle normal general default fallback only available marked""".lower().split()


def vocab():
    v = lexicon()
    for token in sorted(set(SUPPORT+NOUNS+SINGULAR+VERBS)):
        if token not in v:
            v[token] = len(v)+2
    return v


def generate(seed,size):
    r = random.Random(seed)
    pick = r.choice
    old = original(seed+41,size)
    def noun(t):
        return pick([t,t,t,t,t+' '+pick(NOUNS),pick(['a ','an ','the '])+t+' '+pick(SINGULAR),
                     'a '+pick(SINGULAR)+' '+pick(['marked','labelled','tagged','labeled'])+' '+t,
                     'all '+t, 'the '+t+' '+pick(NOUNS)])
    for _ in range(size):
        if r.random()<0.26:
            yield next(old)
            continue
        op = pick('assign assign assign assign default default withdraw reset prefer prefer query query query query reject'.split())
        v = pick(VERBS)
        n = noun('A')
        timing = pick(TIME)
        if op=='assign':
            line = pick([f'{v} {n} to D',f'{v} {n} to D', f'{n} should go to D', f'{n} to D',
                         f'{n} {pick(["go","goes","heads","is routed","is sent","is bound","are sent","must go","will go","should be sent","should go","is assigned"])} to D',
                         f'D {pick(["gets","takes","handles","accepts","receives"])} {n}',
                         f'{n} {pick(["is bound","are bound","is destined","is scheduled"])} for D',
                         f'{pick(["set","make","use","choose"])} D for {n}', f'for {n} use D',
                         f'{n} {pick(["must","should","will"])} be sent to D',
                         f'the {pick(["standing ","usual ","regular ","","current "])}destination for {n} is D',
                         f'for {n} the destination is D', f'{n} belong in D',f'{n} are handled by D',
                         f'for {n} please {v} to D',f'please {v} {n} to D instead',
                         f'{n} {pick(["normally","usually","always","now"])} goes to D',
                         f'{n} {pick(["normally","usually","always","now"])} go to D',
                         f'route {n} to D', f'we {v} {n} to D',f'{n} must be routed to D'])
            where = r.randrange(5)
            if where<=1:
                line = timing+' '+line
            elif where<=3:
                line += ' '+timing
        elif op=='default':
            line = pick([f'{v} everything else to D','by default '+v+' everything to D',
                         'D is our default destination','all other packages go to D',
                         f'otherwise {v} to D','default to D','the fallback is D',
                         'all unmatched '+pick(NOUNS)+' go to D','if nothing matches use D',
                         'the usual destination is D','our default is D','use D as the default',
                         'use D as the new fallback', 'my default destination is D',
                         'D handles everything else','the standard destination is D',
                         'when no rule applies send everything to D',
                         'default destination D','everything else goes to D'])
        elif op in ('withdraw','reset'):
            action = pick(['cancel','revoke','delete','withdraw','remove','drop','clear','forget'])
            obj = pick(['rule','instruction','routing','assignment','destination'])
            det = pick(['the','the old','the earlier','the existing','the previous','the current','any','all prior'])
            obj = obj+'s' if det.startswith('all') and obj!='routing' else obj
            target = pick(['the default','the default rule','the fallback']) if op=='reset' else pick([
                f'{det} {obj} for A',f'{det} A {obj}',f'{det} {obj} for {n}','A','the rule for A','the A rule'])
            line = action+' '+target
        elif op=='prefer':
            line = pick([f'{n} takes priority', f'{n} has priority', f'{n} comes first',
                         f'{n} always take priority',f'{n} go first',f'{n} have priority',
                         f'give {n} precedence',f'give {n} priority',f'give {n} the highest priority',
                         f'priority goes to {n}',f'give priority to {n}',f'prefer {n}',
                         f'prioritize {n}',f'{n} takes precedence',f'{n} wins any tie',
                         f'make {n} the top priority', f'{n} overrides everything else'])
        elif op=='query':
            n = pick([n, n,'A','A and B','A and B','an A and B item',
                       'items marked A and B','a parcel marked both A and B','both A and B',
                       'a '+pick(SINGULAR)+' with labels A and B','A but not X',
                       'a parcel marked A but not X','a A but not X parcel','A and not X',
                       'an A item that is also B','a '+pick(SINGULAR)+' that is A but not X'])
            line = pick([f'where {pick(["should","will","does","do","must","would"])} {n} go',
                         f'where do I {v} {n}', f'where should I {v} {n}', f'where is {n} sent',
                         f'which {pick(["city","place","destination","address"])} gets {n}',
                         f'which destination for {n}', f'what is the destination for {n}',
                         f'where should {n} be sent',f'which location should receive {n}',
                         f'where does {n} belong', f'what destination should I use for {n}',
                         f'where would you {v} {n}',f'where should {n} go', f'where do {n} belong'])
            line = line+' T' if r.random()<0.55 else 'T '+line
        else:
            line = pick([f'do not {v} A to D', f'{v} it to D',f'never {v} A to D',
                         f'{v} A to D or E', 'cancel the rule',f'{v} A to D unless I call',
                         'where should A go',f'{v} A when ready','what about that one',
                         'cancel it','A goes to D when I say so','A must not go to D',
                         'I might send A to D', 'please take it there'])
        if r.random()<0.22:
            line = pick(['please','now','actually','normally','generally','update','kindly'])+' '+line
        vals = dict(zip('AB',r.sample(WORDS,2)))
        vals.update(X=r.choice(WORDS),D=pick(PLACES),E=pick(PLACES),T=pick(['today','tomorrow']))
        ws=line.split()
        tokens=[vals.get(w,w) for w in ws]
        if r.random()<0.8:
            tokens[0]=tokens[0].capitalize()
        tags=[{'A':1,'B':1,'D':2,'T':3,'X':4}.get(w,0) for w in ws]
        if op=='reject':
            tags=[-100]*len(tokens)
        yield tokens,tags,OPS.index(op)
