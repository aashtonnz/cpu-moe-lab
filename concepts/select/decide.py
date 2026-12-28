"""Learn which parts of a routes-and-obstacles explanation still fit."""
from random import Random

from choose import deductions
from grow import ask, closure, diagram, refine
from logic import ALL, build, compact, paths
from questions import BUDGETS, fit, question, route_query, union, vote
from scope import bits


def winners(data):
    """In a success, eliminate only routes which cannot explain THIS success."""
    no = [x for x,y in data.items() if not y]
    yes = [x for x,y in data.items() if y]
    roots = 0
    proof = []
    while True:
        before = roots
        choices = {}
        for p in yes:
            # Absent non-routes cannot be blockers of n if n has no extra
            # facts apart from routes. Thus no route in n can win in p.
            remove = [n for n in no if not (n & ~p & ~before)]
            left = p & ~union(remove)
            if not left:
                return roots, {}, proof+[(p,remove,0)]
            if left.bit_count()==1 and not roots & left:
                roots |= left
                proof.append((p,remove,left))
            choices[p] = left
        if roots==before:
            return roots, choices, proof


def condition(data, roots, group, positives):
    # If the group has one common closure condition, all its ingredients
    # occur in every failure. Each success must miss at least one ingredient.
    failures = [n for n,y in data.items() if not y and n & group]
    pool = ALL ^ roots
    for n in failures:
        pool &= n
    needs = compact(pool & ~p for p in positives)
    if failures and (not pool or 0 in needs):
        return None
    forced = union(x for x in needs if x.bit_count()==1) if failures else 0
    return dict(routes=group, pool=pool, required=forced, missing=needs, failed=bool(failures))


def explain(data):
    roots,choices,proof = winners(data)
    if proof and not proof[-1][2]:
        return dict(kind='diagram',why='no-winner',proof=proof)
    pending = [left for left in choices.values() if not left & roots]
    if pending or not roots:
        return dict(kind='search',roots=roots,pending=pending)
    _,_,conflict = deductions(data)
    if not conflict:
        block = condition(data,roots,roots,choices)
        if block:
            return dict(kind='shared',roots=roots,parts=[block])
        return dict(kind='multiple',roots=roots,rule=fit(data))
    # A route can only account for p if its largest possible conjunction
    # permits p. Re-test any disputed successes without the current routes.
    groups = bits(roots)
    possible = [condition(data,roots,r,[]) for r in groups]
    winners_by_route = {r:[] for r in groups}
    for p,left in choices.items():
        feasible = [s['routes'] for s in possible if s and s['routes'] & left and
                    (not s['failed'] or s['pool'] & ~p)]
        if not feasible:
            if left & ~roots:
                return dict(kind='search',roots=roots,pending=[left & ~roots])
            return dict(kind='diagram',why='incompatible-conditions',conflict=conflict)
        if len(feasible)==1:
            winners_by_route[feasible[0]].append(p)
    parts = [condition(data,roots,r,winners_by_route[r]) for r in groups]
    if not all(parts):
        return dict(kind='diagram',why='incompatible-conditions',conflict=conflict)
    return dict(kind='separate',roots=roots,parts=parts,conflict=conflict)


def split(part,roots,data,step):
    group,pool,forced = part['routes'],part['pool'],part['required']
    free = pool ^ forced
    if part['failed'] and not free:
        return None
    # Keep the same route while shrinking a failure.
    routes = sorted(bits(group),key=lambda r:(not any(x & roots==r and not y and x & pool==pool for x,y in data.items()),bool(r&63)))
    if part['failed']:
        routes = routes[:1]
    def attempt(mask,purpose):
        for route in routes:
            req = mask|route
            x = closure(req)
            if (x not in data and x & roots==route and
                    x & pool==mask and not any(c & ~x==c for c in part['missing'])):
                return req,purpose
    if not part['failed']:
        # Check whether any condition can close this route.
        for mask in (pool,pool & ~63,*[pool & (~63|r) for r in bits(63 & pool)]):
            result = attempt(mask,'dense')
            if result:
                return result
        return None
    unresolved = [c for c in part['missing'] if not c & forced]
    if not unresolved and forced:
        result = attempt(forced,'confirm')
        if result:
            return result
    rng = Random(step+84000)
    bag = unresolved[0] if unresolved else free
    common = bag
    if group.bit_count()==1 and not forced:
        for c in unresolved:
            common &= c
    for i in range(12):
        # Split a smallest missing set. If one ingredient could still
        # suffice, try ruling out half of those possibilities at once.
        target = common if common and i<5 and common.bit_count()>2 else bag
        if i==0 and common and common.bit_count()<=2 and not forced and group.bit_count()==1:
            result = attempt(common,'test-single')
            if result:
                return result
        drop = sum(rng.sample(bits(target),max(1,target.bit_count()//2)))
        result = attempt(pool ^ drop,'isolate')
        if result:
            return result
    return None


def propose(data,model,step,checked):
    kind = model['kind']
    if kind=='diagram':
        support,bins,_ = refine(data,0)
        req,goal = ask(bins,support,step,set(data))
        return req,'diagram-'+goal
    if 0 not in data:
        return 0,'empty'
    roots = model['roots']
    no = [x for x,y in data.items() if not y]
    if roots.bit_count()>=2 and 'together' not in checked:
        req = union(bits(roots)[:2])
        if req not in data and closure(req)==req:
            return req,'together'
    if kind=='search':
        if model['pending']:
            req = route_query(model['pending'],no,data)
            if req and req[0].bit_count()>3:
                for v in sorted(model['pending'],key=int.bit_count):
                    if v & req[0]==req[0] and req[0].bit_count()*4>3*v.bit_count():
                        sub = sum(Random(step).sample(bits(v),v.bit_count()//2))
                        if closure(sub) not in data:
                            return sub,'route'
            if req:
                return req[:2]
    else:
        if 'scout' not in checked:
            pool = ALL & ~union(no) & ~roots
            if pool and not closure(pool) & roots and closure(pool) not in data:
                return pool,'scout'
        if 'strip' not in checked and (kind=='multiple' or roots.bit_count()==1 and not any(n & roots for n in no)):
            # Retry a mixture of successful situations without any known route.
            mask = union(x for x,y in data.items() if y) & ~roots & ~63
            for q in [mask & Random(84).getrandbits(258),mask]:
                if q and q not in data:
                    return q,'strip'
        if roots.bit_count()==1:
            if roots not in data and closure(roots)==roots:
                return roots,'verify'
            return question(data,step,'split')[:2]
        if kind in ('shared','multiple'):
            for n in sorted(no,key=int.bit_count):
                if n & roots and n & roots!=roots and n|roots not in data and closure(n|roots)==n|roots:
                    if ('restore' not in checked and (n & ~roots).bit_count()<200 and roots.bit_count()==2) or kind=='multiple':
                        return n|roots,'restore'
            if kind=='multiple':
                for r in bits(roots):
                    if r not in data and closure(r)==r:
                        return r,'verify'
                return question(data,step,'split')[:2]
        if kind=='shared':
            part = model['parts'][0]
            if part['failed'] and part['pool']==part['required']:
                mask = roots|part['pool']
                if mask not in data and closure(mask)==mask:
                    return mask,'compare'
        if kind=='shared' and not model['parts'][0]['failed']:
            if 'screen' not in checked and roots.bit_count()==2:
                rng = Random(84000+step)
                mask = rng.getrandbits(258) & ~roots & ~63
                for r in bits(roots):
                    if mask|r not in data and closure(mask|r)==mask|r:
                        return mask|r,'screen'
            for r in bits(roots):
                for pool in [ALL & ~roots,ALL & ~roots & ~63]:
                    if pool|r not in data and closure(pool|r)==pool|r:
                        return pool|r,'dense'
        for part in sorted(model['parts'],key=lambda s:s['pool'].bit_count()):
            req = split(part,roots,data,step)
            if req:
                return req
    return question(data,step,'split')[:2]


def predict(model,x):
    kind = model['kind']
    if kind in ('multiple','search'):
        return vote(model['rule'],x)
    uncertain = False
    for s in model['parts']:
        if not x & s['routes']:
            continue
        if any(not x & c for c in s['missing']):
            return 'Y'
        if not s['failed'] or s['pool'] & ~x:
            uncertain = True
    return '?' if uncertain else 'N'


def strategy(log,reply,declines):
    data = {x:y for x,y in log if y is not None}
    trace,states,replays = [],{},{}
    checked = set()
    complement = None
    model = explain(data)
    for b in BUDGETS:
        while len(trace)<b:
            step = len(trace)
            if complement is not None and complement not in data and model['kind']=='search':
                req,goal = complement,'complement'
            else:
                req,goal = propose(data,model,step,checked)
            g = build(req)
            x = paths(g,(0,1))
            assert x==closure(req) and x not in data
            y = None if step in declines else reply(g,(0,1))
            trace.append(dict(request=hex(req),actual=hex(x),answer=y,purpose=goal,mode=model['kind']))
            if y is not None:
                complement = None
                if not y and goal=='route' and model['kind']=='search' and not model['roots'] and 'complement' not in checked:
                    for v in sorted(model['pending'],key=int.bit_count):
                        if x&v==x and v!=x and closure(v^x)==v^x:
                            complement=v^x
                            break
                data[x] = y
                checked.add(goal)
                model = explain(data)
        support,bins,_ = refine(data,0)
        replays[b] = ('diagram',diagram(bins,support))
        state = dict(model,rule=fit(data)) if model['kind']=='search' else model
        states[b] = replays[b] if model['kind']=='diagram' else ('choice',state)
    return dict(trace=trace,final=model),states,replays
