"""Question-driven rule composition. The learner sees only training links and queried labels."""
from itertools import product
import random

from reason import RULES, STEPS, Table, indices
from expand import Library, PROGRAMS

N = len(RULES)
BASE = len(PROGRAMS)
LONG = tuple(product(STEPS, repeat=4))
NEG = BASE + len(LONG)
EXCEPT = NEG + N
WIDTH = EXCEPT + N*N
ONES = (1 << N) - 1
# Exclude P unless P from the language.
FULL = ((1 << WIDTH) - 1) ^ sum(1 << (EXCEPT + i*(N+1)) for i in range(N))
METHODS = ('stop', 'audit', 'repair', 'random', 'wide')
BUDGETS = (12, 24, 32, 48, 64)


def expression(i):
    if i < BASE:
        return ('path' if i < N else 'either', *(RULES[x] for x in PROGRAMS[i]))
    if i < NEG:
        return ('long', LONG[i-BASE])
    if i < EXCEPT:
        return ('negated', RULES[i-NEG])
    p, q = divmod(i-EXCEPT, N)
    return ('unless', RULES[p], RULES[q])


def long_votes(graph, pairs):
    """Compose an extra step onto every length-three prefix, retaining diagonal states."""
    adj = graph.adjacency()
    votes = dict.fromkeys(pairs, 0)
    for u in range(len(graph.nodes)):
        frontier = [1 << u]
        for _ in range(4):
            nxt = []
            for mask in frontier:
                for step in STEPS:
                    reached = 0
                    for z in indices(mask):
                        reached |= adj[step][z]
                    nxt.append(reached)
            frontier = nxt
        for i, mask in enumerate(frontier):
            for v in indices(mask & ~(1 << u)):
                votes[u, v] |= 1 << i
    return votes


def compose(short, long):
    """One bit per program voting yes. Block p contains all Q absent when P holds."""
    walks = short & ONES
    absent = ONES ^ walks
    starts = sum(1 << (N*i) for i in indices(walks))
    return short | (long << BASE) | (absent << NEG) | ((starts * absent) << EXCEPT)


class Space:
    predict = Table.predict
    update = Table.update
    question = Table.question
    learn = Table.learn

    def __init__(self, graph, wide=False):
        self.graph = graph
        self.yes = Library(graph, 0, 'expanded').yes
        self.full = (1 << BASE)-1
        if wide:
            self.grow({})

    def grow(self, log):
        """Synthesize only viable exception clauses, then compile votes for future questions."""
        longer = long_votes(self.graph, self.yes)
        keep = (1 << (EXCEPT-BASE)) - 1
        # For P unless Q, each positive needs P and forbids Q. A false positive needs Q.
        allowed = [ONES ^ (1 << p) for p in range(N)]
        for pair, value in log.items():
            active = self.yes[pair] & ONES
            votes = longer[pair] | ((ONES ^ active) << len(LONG))
            keep &= votes if value else ~votes
            if value:
                for i in range(N):
                    allowed[i] = (allowed[i] & ~active) if active >> i & 1 else 0
            else:
                for i in indices(active):
                    allowed[i] &= active
        # With nonempty log, caller has eliminated every old program.
        old = 0 if log else self.full
        mask = old | (keep << BASE) | (sum(bits << (i*N) for i, bits in enumerate(allowed)) << EXCEPT)
        self.full = FULL
        self.yes = {p: compose(m, longer[p]) for p, m in self.yes.items()}
        return mask


def probe(table, mask, used, seen, count, rng):
    choices = [p for p in table.yes if p not in used]
    if rng is not None:
        return rng.choice(choices)
    want_yes = count % 3 != 2
    def rank(p):
        votes = table.yes[p]
        return (bool(votes & mask) == want_yes, (votes & ONES & ~seen).bit_count())
    return max(choices, key=rank)


def fit(graph, answer, method):
    if method not in METHODS:
        raise ValueError('Unknown policy')
    table = Space(graph, method == 'wide')
    mask = table.full
    rng = random.Random(6601) if method == 'random' else None
    trace, log, points = [], {}, {}
    checks = seen = 0
    for budget in BUDGETS:
        while mask and len(log) < min(budget, len(table.yes)):
            p = table.question(mask)
            prior = None
            if p is None:
                if method == 'stop':
                    break
                p = probe(table, mask, log, seen, checks, rng)
                checks += 1
                prior = bool(table.yes[p] & mask)
            if p in log:
                raise ValueError('Repeated question')
            value = answer(p)
            log[p] = value
            seen |= table.yes[p] & ONES
            before = mask.bit_count()
            mask = table.update(mask, p, value)
            grew = False
            if not mask and table.full != FULL and method in ('repair', 'random'):
                mask = table.grow(log)
                grew = True
            trace.append(dict(pair=p, yes=value, prior=prior, before=before,
                              grew=grew, left=mask.bit_count()))
        points[budget] = (len(log), mask)
    return trace, points
