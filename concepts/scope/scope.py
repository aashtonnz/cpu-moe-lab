"""Probe a shared obstacle hypothesis and optionally keep verified routes."""
from random import Random

from choose import challenge, deductions
from grow import ask, closure, diagram, refine
from logic import ALL, build, paths
from probe import guard, probe
from questions import BUDGETS, fit, question
from reason import indices


def bits(x):
    return [1<<i for i in indices(x)]


def possibilities(data, roots):
    # Each route has at most one blocker. Zero stands for no blocker.
    out = {}
    for r in bits(roots):
        possible = ALL & ~roots
        open_route = True
        for x,y in data.items():
            if not x & r:
                continue
            if not y:
                possible &= x
                open_route = False
            elif x & roots == r:
                possible &= ~x
        out[r] = bits(possible)+([0] if open_route else [])
    return out


def contrast(data, roots, count):
    if roots.bit_count()<2 or count>=4:
        return None
    guesses = possibilities(data,roots)
    # If the original deductions forced a spurious route, test it directly.
    for r,choices in guesses.items():
        if not choices and r not in data and closure(r)==r:
            return r
    # Reuse the experiment that has already narrowed the obstacle down.
    # The second observation need only add a route or exchange two routes.
    best = None
    for r,choices in guesses.items():
        if not choices or 0 in choices or len(choices)>8:
            continue
        for s,other in guesses.items():
            if s==r or not other:
                continue
            for n,y in data.items():
                if y or not n&r or n&s:
                    continue
                rest = n & ~roots
                chance = sum(not (o & rest) for o in other)/len(other)
                if chance<.5:
                    continue
                for t in [n|s,rest|s]:
                    if t not in data and closure(t)==t:
                        score = (chance,-len(choices),-rest.bit_count(),-t)
                        if best is None or score>best[0]:
                            best = score,t
            if len(choices)<=2:
                context = sum(choices)
                # Compare the leading candidate directly on both routes.
                for t in (context|r,context|s):
                    if t not in data and closure(t)==t:
                        score = (.6,-len(choices),-context.bit_count(),-t)
                        if best is None or score>best[0]:
                            best = score,t
                        break
    return best[1] if best else None


def local(data,roots):
    if roots.bit_count()<2 or any(y and not x & roots for x,y in data.items()):
        return None
    opts = possibilities(data,roots)
    if not all(opts.values()):
        return None
    # Require at least one jointly consistent choice. A route can account
    # for a set of successes whenever its candidate obligation is met.
    successes = [x for x,y in data.items() if y]
    coverage = []
    for r,options in opts.items():
        masks = {sum(1<<j for j,x in enumerate(successes) if r & x and not o & x)
                 for o in options}
        coverage.append([m for m in masks if not any(m!=n and m & n==m for n in masks)])
    possible = {0}
    for covers in coverage:
        possible = {a | b for a in possible for b in covers}
        if (1<<len(successes))-1 in possible:
            break
    else:
        return None
    return dict(kind='local',routes=list(opts),options=list(opts.values()))


def predict(model,x):
    uncertain = False
    for r,options in zip(model['routes'],model['options']):
        if r & x:
            outcomes = {bool(o & x) for o in options}
            if outcomes=={False}:
                return 'Y'
            if len(outcomes)>1:
                uncertain = True
    return '?' if uncertain else 'N'


def isolate(data,model,step):
    # Verify the retained routes in isolation, then split the candidate causes.
    for r in model['routes']:
        if r not in data and closure(r)==r:
            return r,'verify-route'
    rng = Random(82000+step)
    for r,opts in sorted(zip(model['routes'],model['options']),key=lambda pair:len(pair[1])):
        if len(opts)<=1:
            continue
        choices = [v for v in opts if v]
        for _ in range(16):
            q = r | sum(rng.sample(choices,len(opts)//2))
            if q not in data and closure(q)==q:
                return q,'isolate-blocker'
    return None


def strategy(log,reply,declines,repair):
    data = {x:y for x,y in log if y is not None}
    trace,states = [],{}
    checked,probes = False,set()
    complement = first = None
    forced,_,proof = deductions(data)
    keep, comparisons = 0, 0
    if proof:
        first = 0
    for b in BUDGETS:
        while len(trace)<b:
            step = len(trace)
            if proof:
                model = local(data,keep) if repair else None
                pair = isolate(data,model,step) if model else None
                if pair:
                    req,reason = pair
                else:
                    support,bins,_ = refine(data,0)
                    req,kind = ask(bins,support,step,set(data))
                    reason = 'diagram-'+kind
            else:
                if complement is not None and complement not in data:
                    special = complement,'other-half'
                else:
                    special = challenge(data,forced,step,probes)
                if special:
                    req,reason = special[:2]
                else:
                    req = contrast(data,forced,comparisons)
                    if req is not None:
                        reason = 'compare'
                    else:
                        req = probe(data,checked)
                        if req is None:
                            req,reason,_ = question(data,step,'split')
                        else:
                            reason = 'probe'
            graph = build(req)
            x = paths(graph,(0,1))
            assert x==closure(req) and x not in data
            y = None if step in declines else reply(graph,(0,1))
            trace.append(dict(request=hex(req),actual=hex(x),answer=y,purpose=reason))
            if y is not None:
                data[x] = y
                complement = special[2] if reason=='halve' and not y else None
                if reason=='probe':
                    checked = True
                if reason in ('empty','together','restore'):
                    probes.add(reason)
                if reason=='compare':
                    comparisons += 1
                if not proof:
                    prev = forced
                    forced,_,proof = deductions(data)
                    if proof:
                        first = step+1
                        keep = prev
        if proof:
            model = local(data,keep) if repair else None
            if model and all(data.get(r) is True for r in model['routes']):
                states[b] = 'local',model
            else:
                support,bins,_ = refine(data,0)
                states[b] = 'diagram',diagram(bins,support)
        else:
            states[b] = guard(data,fit(data))
    return dict(trace=trace,first=first,proof=proof,keep=hex(keep)),states
