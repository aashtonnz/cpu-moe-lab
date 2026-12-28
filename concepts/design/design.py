"""Design four-object experiments using the predictions of surviving programs."""
import random
from functools import lru_cache

from learn import LONG, ONES, expression
from reason import RULES, Graph, indices

EDGES = tuple((u,t,v) for u in range(4) for t in (1,2,3) for v in range(4) if u!=v)
PATHS = {p:i for i,p in enumerate(RULES+LONG)}
POLICIES = ('dense','sample','design')
BUDGETS = (32,40,48,64)


def small(code):
    return Graph(('A','B','C','D'),frozenset(EDGES[i] for i in indices(code)))


@lru_cache(maxsize=20000)
def paths(code):
    """Pack reachable words in length order, with earlier symbols more significant."""
    adj = [[] for _ in range(4)]
    for i in indices(code):
        u,t,v = EDGES[i]
        adj[u].append((2*t-2,v))
        adj[v].append((2*t-1,u))
    suffix = [0,1,0,0]
    scale = 1
    offset = result = 0
    for _ in range(4):
        nxt = [0]*4
        for u,row in enumerate(adj):
            for j,v in row:
                nxt[u] |= suffix[v] << (scale*j)
        suffix = nxt
        result |= suffix[0] << offset
        scale *= 6
        offset += scale
    return result


def rule_test(i):
    kind,*steps = expression(i)
    return kind,tuple(1 << PATHS[p] for p in steps)


class Active:
    """Restrict temporary simulations to the current rules, preserving their bit positions."""
    def __init__(self, space, mask):
        self.mask = mask
        self.old = [(1<<i,*rule_test(space.old[i]))
                    for i in indices(mask & ((1 << len(space.old))-1))]
        self.blocks = {}
        for p, blocks in space.blocks.items():
            items = []
            for q,(offset, rs) in blocks.items():
                active = (mask >> offset) & rs
                if active:
                    items.append((1 << q,offset,active))
            if items:
                self.blocks[1 << p] = items

    def votes(self, code):
        bits = paths(code)
        yes = 0
        for position,kind,tests in self.old:
            value = bits & tests[0]
            if kind == 'either':
                value = value or bits & tests[1]
            elif kind == 'negated':
                value = not value
            elif kind == 'unless':
                value = value and not bits & tests[1]
            if value:
                yes |= position
        short = bits & ONES
        for root, blocks in self.blocks.items():
            if short & root:
                for q,offset,rs in blocks:
                    yes |= (rs & ~short if short & q else rs) << offset
        return yes


def propose(space, mask, used, step, policy):
    active = Active(space, mask)
    rng = random.Random(69000+step)
    size = mask.bit_count()
    cache = {}
    def assess(code):
        if code not in cache:
            votes = active.votes(code)
            n = votes.bit_count()
            balance = -1 if code in used else min(n,size-n)
            cache[code] = (balance,-code.bit_count(),-code,votes)
        return cache[code]
    seeds = [sum(1<<j for j in rng.sample(range(36),rng.randint(5,24)))
             for _ in range(88 if policy=='sample' else 16)]
    best = max(seeds,key=assess)
    trail = [best]
    if policy=='design':
        for _ in range(2):
            best = max([best]+[best ^ (1<<i) for i in range(36)],key=assess)
            trail.append(best)
    rank,_,_,votes = assess(best)
    return best, votes, rank, [(c,assess(c)[0]) for c in trail], len(cache)


def fixed_choice(bank, mask, audits):
    size = mask.bit_count()
    best = 0
    key = None
    if size>1:
        for k,(votes,_) in bank.items():
            n = (votes & mask).bit_count()
            score = min(n,size-n)
            if score>best:
                key,best = k,score
    if key is None:
        def rank(k):
            votes, complexity = bank[k]
            return (bool(mask & votes)==(audits%3!=2),complexity)
        key = max(bank,key=rank)
    return key,best


def run(space, fixed, initial, reply, policy):
    if policy not in POLICIES:
        raise ValueError('Unknown policy')
    mask, bank = space.full, fixed.copy()
    used, trace, points = set(), [], {}
    audits = 0
    for budget in BUDGETS:
        while mask and len(trace)+initial<budget:
            step = len(trace)+1
            key,normal = fixed_choice(bank,mask,audits)
            before = mask.bit_count()
            trail, tried, rank = [],0,-1
            if policy!='dense' and before>1:
                code, synth, rank, trail, tried = propose(space,mask,used,step,policy)
            if rank>0 and rank>=normal:
                used.add(code)
                source, pair, votes = 'small',(0,1),synth
            else:
                source,pair = key
                code = None
                votes = bank.pop(key)[0] & mask
                if not normal:
                    audits += 1
            value = reply(step,source,pair,code)
            if value is not None:
                if type(value)!=bool:
                    raise ValueError('Bad reply')
                mask &= votes if value else ~votes
            trace.append(dict(source=source,pair=pair,code=code,answer=value,before=before,
                              yes_votes=votes.bit_count(),left=mask.bit_count(),
                              dense_split=normal,trail=trail,tried=tried))
        points[str(budget)] = (len(trace)+initial,mask)
    return trace,points
