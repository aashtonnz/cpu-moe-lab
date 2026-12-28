"""Change strategy only when the assumed global route rule has a contradiction."""
from random import Random
from reason import indices
from grow import ask, closure, diagram, refine
from logic import build, paths
from probe import guard, probe
from questions import BUDGETS, fit, question


def deductions(data):
    """Return forced routes, impossible routes and a replayable proof if inconsistent."""
    positive = [x for x,y in data.items() if y]
    negative = [x for x,y in data.items() if not y]
    forced = excluded = 0
    steps = []
    while True:
        before = (forced,excluded)
        for p in positive:
            left = p & ~excluded
            if not left:
                return forced,excluded,steps+[['impossible',hex(p)]]
            if left.bit_count()==1 and not left & forced:
                forced |= left
                steps.append(['required',hex(p),hex(left)])
        for n in negative:
            if not n & ~excluded:
                continue
            # The blockers in n are a subset of the blockers in a success.
            # Thus n can only have failed because it contains no route.
            for p in positive:
                if n & ~p & ~forced == 0:
                    excluded |= n
                    steps.append(['exclude',hex(n),hex(p)])
                    if forced & n:
                        return forced,excluded,steps+[['conflict',hex(forced & n)]]
                    break
        if (forced,excluded)==before:
            return forced,excluded,[]


def challenge(data,forced,step,probes):
    # If both halves of a success fail, it contains no possible route.
    if 0 not in data:
        return 0,'empty'
    if not forced and 4<=step<10:
        rng = Random(80000+step)
        successes = sorted((x for x,y in data.items() if y),key=lambda x:(x.bit_count(),x))
        for p in successes:
            for _ in range(5):
                a = sum(1<<i for i in rng.sample(list(indices(p)),p.bit_count()//2))
                b = p ^ a
                if a and b and closure(a)==a and closure(b)==b and a not in data and b not in data:
                    return a,'halve',b
    if forced.bit_count()>=2:
        if 'together' not in probes and closure(forced)==forced and forced not in data:
            return forced,'together'
        # Adding more proven routes to a blocked situation cannot unblock it.
        for n,y in data.items():
            if 'restore' in probes or y or not n & forced or n & forced == forced:
                continue
            mask = n | forced
            if closure(mask)==mask and mask not in data:
                return mask,'restore'
    return None


def strategy(log, reply, declines, active):
    data = {x:y for x,y in log if y is not None}
    trace,states,retained = [],{},{}
    checked,probes = False,set()
    complement = None
    first = None
    forced,_,proof = deductions(data)
    if proof:
        first = 0
    for b in BUDGETS:
        while len(trace)<b:
            step = len(trace)
            special = None
            if active and not proof:
                if complement is not None and complement not in data:
                    special = complement,'other-half'
                else:
                    special = challenge(data,forced,step,probes)
            if proof:
                support,bins,_ = refine(data,0)
                req,kind = ask(bins,support,step,set(data))
                reason = 'diagram-'+kind
            elif special:
                req,reason = special[:2]
            else:
                req = probe(data,checked)
                if req is not None:
                    reason = 'probe'
                else:
                    req,reason,_ = question(data,step,'split')
            graph = build(req)
            x = paths(graph,(0,1))
            assert x==closure(req) and x not in data
            y = None if step in declines else reply(graph,(0,1))
            trace.append(dict(request=hex(req),actual=hex(x),answer=y,purpose=reason))
            if y is not None:
                data[x] = y
                if reason=='halve' and not y:
                    complement = special[2]
                else:
                    complement = None
                if reason=='probe':
                    checked = True
                if reason in ('empty','together','restore'):
                    probes.add(reason)
                if not proof:
                    forced,_,proof = deductions(data)
                    if proof:
                        first = step+1
        retained[b] = guard(data,fit(data))
        if proof:
            support,bins,_ = refine(data,0)
            states[b] = 'diagram',diagram(bins,support)
        else:
            states[b] = retained[b]
    return dict(trace=trace,first=first,proof=proof),states,retained
