"""Choose experiments for a disjunction of routes subject to monotone obstacles."""
from random import Random

from grow import ask, closure, diagram, predict, refine
from logic import ALL, build, compact, paths
from reason import indices

BUDGETS = (0, 8, 16, 24, 32, 48)


def union(masks):
    result = 0
    for x in masks:
        result |= x
    return result


def routes(data):
    # A negative contained in a positive cannot contain a route. Any obstruction
    # in the smaller set would have blocked the larger set as well.
    yes = [x for x, y in data.items() if y]
    no = [x for x, y in data.items() if not y]
    banned = union(x for x in no if any(x & p == x for p in yes))
    needed = [x & ~banned for x in yes]
    proven = union(x for x in needed if x.bit_count() == 1)
    pending = [x for x in needed if not x & proven]
    return proven, pending, banned, no


def fit(data):
    roots, pending, _, no = routes(data)
    obstacles = compact(x & ~roots for x in no if x & roots)
    if 0 in pending or 0 in obstacles or not roots:
        support, bins, _ = refine(data, 0)
        return dict(kind='diagram', model=diagram(bins, support))
    rng = Random(78)
    tentative = []
    for b in obstacles:
        needs = compact([b]+[b & ~x for x,y in data.items() if y])
        if 0 in needs:
            support, bins, _ = refine(data,0)
            return dict(kind='diagram', model=diagram(bins,support))
        if any(c.bit_count()>1 for c in needs) or len(needs)!=b.bit_count():
            guesses = candidates(needs,rng)
            tentative.append(guesses)
    return dict(kind='routes', roots=roots, blocks=obstacles, pending=len(pending), tentative=tentative)


def vote(model, x):
    if model['kind']=='diagram':
        return predict(model['model'],x)
    if not model['roots'] & x:
        return 'N'
    if any(x & b == b for b in model['blocks']):
        return 'N'
    for guesses in model['tentative']:
        if sum(x & g == g for g in guesses)*2 > len(guesses):
            return 'N'
    return 'Y'


def route_query(pending, no, data):
    # Search within a success. Prefer facts shared by many successes and few failures.
    terms = list(indices(union(pending)))
    weight = {}
    for k in terms:
        hit = sum(x>>k & 1 for x in pending)
        miss = sum(x>>k & 1 for x in no)
        weight[k] = 4**min(hit,12) / (1+miss)**2
    bag = min(pending, key=lambda x: (sum(weight[i] for i in indices(x)) /
                                      max(weight[i] for i in indices(x)), x.bit_count()))
    order = sorted(indices(bag), key=lambda k: -weight[k])
    goal = sum(weight[i] for i in order)/2
    request, score = 0, 0
    for k in order:
        if score >= goal:
            break
        request |= 1<<k
        score += weight[k]
    for mask in [request, bag ^ request]+[1<<i for i in order]:
        if mask and closure(mask) not in data:
            return mask, 'route', None


def candidates(needs, rng):
    # Random inclusion-minimal sets that meet every constraint in this bag.
    # Frequencies here are a heuristic, not calibrated probabilities.
    guesses = []
    mandatory = union(c for c in needs if c.bit_count()==1)
    for _ in range(48):
        chosen = mandatory
        order = []
        for c in needs:
            if not c & chosen:
                bit = 1<<rng.choice(list(indices(c)))
                chosen |= bit
                order.append(bit)
        for bit in order:
            if all(c & (chosen ^ bit) for c in needs):
                chosen ^= bit
        guesses.append(chosen)
    return guesses


def obstacle_query(roots, data, rng, method):
    active = (roots & ~63) or roots
    route = active & -active
    yes = [x & ~roots for x,y in data.items() if y]
    bags = compact(x & ~roots for x,y in data.items() if not y and x & roots)
    if 0 in bags:
        return None
    for b in bags:
        # If two failures might have the same cause, ask about their overlap.
        overlaps = {b & other for other in bags if other!=b}
        for both in sorted(overlaps, key=lambda v:(v.bit_count(),v)):
            actual = closure(route|both)
            if (not any(both & p == both for p in yes) and actual not in data
                    and not any(actual & bag == bag for bag in bags)):
                return route|both, 'overlap', None
        needs = compact([b]+[b & ~p for p in yes])
        if 0 in needs:
            return None
        free = b & ~union(c for c in needs if c.bit_count()==1)
        if not free:
            continue
        required = b ^ free
        if required and all(c & required for c in needs):
            q = required | route
            if closure(q) not in data and closure(q) & ~roots != b:
                return q, 'confirm', None
        if method=='one':
            for k in indices(free):
                req = route | (b ^ (1<<k))
                if closure(req) not in data:
                    return req, 'one', None
            continue
        guesses = candidates(needs,rng)
        pool = [c for c in needs if c.bit_count()>1][:1] or [free]
        best = None
        valid = []
        for j in range(32):
            group = pool[0] if j<24 else free
            frac = rng.choice([.25,.35,.5,.5])
            remove = sum(1<<i for i in rng.sample(list(indices(group)),max(1,round(group.bit_count()*frac))))
            req = route | (b ^ remove)
            if j%2==0:
                req &= ~(63 & free)
            actual = closure(req)
            rest = actual & ~roots
            if actual in data or rest & ~b or any(rest & p == rest for p in yes):
                continue
            still = sum(g & rest == g for g in guesses)
            rank = (min(still,len(guesses)-still)//3, (b ^ rest).bit_count())
            valid.append((rank,req,still))
            if best is None or rank > best[0]:
                best = rank,req,still
        if best:
            _, req, still = Random(rng.getrandbits(48)).choice(valid) if method=='lottery' else best
            return req, method, [still,len(guesses)-still]
    # Challenge complete explanations by keeping one route and interrupting
    # every known obstruction. Also look for new routes outside the known set.
    for _ in range(12):
        if not bags or rng.randrange(2):
            mask = (ALL & ~roots & ~63) | route
            if mask in data:
                mask |= 63 & ~roots
            for b in bags:
                mask &= ~(1<<rng.choice(list(indices(b))))
            x = closure(mask)
            if x not in data and not any(x & b == b for b in bags):
                return mask, 'challenge', None
        mask = rng.getrandbits(258) & ~roots
        x = closure(mask)
        if x not in data and not x & roots:
            return mask, 'outside', None


def question(data, step, method):
    rng = Random(78000+step)
    if method=='random':
        while True:
            mask = rng.getrandbits(258)
            if closure(mask) not in data:
                return mask,'random',None
    roots,pending,_,no = routes(data)
    if pending and 0 not in pending:
        q = route_query(pending,no,data)
        if q:
            return q
    elif roots and not pending:
        q = obstacle_query(roots,data,rng,method)
        if q:
            return q
    support,bins,_ = refine(data,0)
    mask, purpose = ask(bins,support,step,set(data))
    return mask,'fallback-'+purpose,None


def run(log, reply, declines, method):
    data = {x:y for x,y in log if y is not None}
    trace, states = [], {}
    for b in BUDGETS:
        while len(trace)<b:
            step = len(trace)
            req, reason, votes = question(data,step,method)
            g = build(req)
            x = paths(g,(0,1))
            assert x==closure(req) and x not in data
            y = None if step in declines else reply(g,(0,1))
            if y is not None:
                data[x] = y
            trace.append(dict(request=hex(req),actual=hex(x),answer=y,purpose=reason,votes=votes))
        states[b] = fit(data)
    return trace,states
