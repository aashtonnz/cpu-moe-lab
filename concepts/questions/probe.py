"""T-79. Seek omitted routes before studying exceptions, then guard uncertain answers."""
from questions import BUDGETS, ALL, build, closure, fit, paths, question, routes, union
from logic import infer


def probe(data, checked):
    roots,pending,_,no = routes(data)
    if not roots or pending or checked:
        return None
    # Missing alternatives tend to be absent from most negative examples.
    # Test all facts absent from every failure, stripping the known routes.
    pool = ALL & ~union(no) & ~roots
    if pool and closure(pool) not in data and not closure(pool) & roots:
        return pool


def guard(data, model):
    families = infer(list(data.items()))
    return ('fixed',families) if families else ('new',model)


def learn(log, reply, declines, method='split'):
    data = {x:y for x,y in log if y is not None}
    trace, raw, guarded = [], {}, {}
    checked = False
    for b in BUDGETS:
        while len(trace)<b:
            step = len(trace)
            req = probe(data,checked)
            if req is not None:
                reason, votes = 'probe',None
            else:
                req,reason,votes = question(data,step,method)
            g = build(req)
            x = paths(g,(0,1))
            assert x==closure(req) and x not in data
            y = None if step in declines else reply(g,(0,1))
            if y is not None:
                data[x] = y
                if reason=='probe':
                    checked = True
            trace.append(dict(request=hex(req),actual=hex(x),answer=y,purpose=reason,votes=votes))
        model = fit(data)
        raw[b] = 'new',model
        guarded[b] = guard(data,model)
    return trace,raw,guarded
