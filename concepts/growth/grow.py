"""Learn a partial Boolean function from contrasting examples of graph walks."""
from random import Random
from logic import build, paths
from reason import indices

BUDGETS = (0,32,48,64,96,128,192)


def partition(data, support):
    bins = {}
    for x,y in data.items():
        bins.setdefault(x & support, ([],[]))[int(y)].append(x)
    return bins


def contrasts(bins):
    for no,yes in bins.values():
        for a in no:
            for b in yes:
                yield ((a^b).bit_count(),a,b)


def refine(data,support):
    events = []
    while True:
        bins = partition(data,support)
        witness = next(((a,b) for n,a,b in contrasts(bins) if n==1),None)
        if witness is None:
            return support,bins,events
        a,b = witness
        support |= a^b
        events.append(dict(path=(a^b).bit_length()-1,no=hex(a),yes=hex(b)))


def closure(x):
    # With no direct edge, the separate lanes in build introduce no extra
    # one-, two- or three-hop paths. Always measure the chosen graph again.
    return paths(build(x),(0,1)) if x & 63 else x


def bisect(a,b,support,rng,used):
    diff = list(indices(a^b))
    best = None
    for _ in range(8):
        half = sum(1<<i for i in rng.sample(diff,len(diff)//2))
        for request in (a^half,b^half):
            x = closure(request)
            if x in used or x & support != a & support:
                continue
            d1,d2 = (x^a).bit_count(),(x^b).bit_count()
            score = (max(d1,d2),d1+d2,request.bit_count())
            if best is None or score<best[0]:
                best = score,request
            if max(d1,d2)==(len(diff)+1)//2:
                return request
    return best[1] if best else None


def ask(bins,support,step,used):
    rng = Random(75000+step)
    pairs = sorted(contrasts(bins))
    for n,a,b in pairs[:6]:
        request = bisect(a,b,support,rng,used)
        if request is not None:
            return request,'isolate'
    # Seek unobserved rows first. Vary unrelated paths to reveal hidden
    # distinctions even after all currently visible rows have been filled.
    selected = list(indices(support))
    if len(selected)<=10:
        keys = [0]
        for k in selected:
            keys.extend([m|(1<<k) for m in keys])
        vacant = [k for k in keys if k not in bins]
    else:
        vacant = []
    for _ in range(40):
        if vacant:
            key = rng.choice(vacant)
            purpose = 'fill'
        elif bins and step%3==0:
            key = rng.choice(list(bins))
            purpose = 'challenge'
        else:
            key = rng.getrandbits(258) & support
            purpose = 'explore'
        rest = rng.getrandbits(258) & ~support
        if step%4==0:
            rest |= rng.getrandbits(258) & ~support
        elif step%4==2:
            rest &= rng.getrandbits(258)
        request = key | rest
        x = closure(request)
        if x not in used and x & support == key:
            return request,purpose
    # A formal combination may be impossible because short paths imply others.
    while True:
        request = rng.getrandbits(258)
        if closure(request) not in used:
            return request,'explore'


def diagram(bins,support):
    """Bottom-up reduction of a sparse ordered decision tree. IDs 0,1,2 are N,Y,?."""
    rows = {x:2 if a and b else int(bool(b)) for x,(a,b) in bins.items()}
    nodes,shared = [],{}
    for k in reversed(list(indices(support))):
        bit = 1<<k
        parents = {}
        for p in sorted({x & ~bit for x in rows}):
            low,high = rows.get(p,2),rows.get(p|bit,2)
            if low==high:
                parents[p] = low
                continue
            key = (k,low,high)
            if key not in shared:
                shared[key] = 3+len(nodes)
                nodes.append(key)
            parents[p] = shared[key]
        rows = parents
    return dict(root=rows.get(0,2),nodes=nodes,features=list(indices(support)))


def predict(model,x):
    node = model['root']
    while node>=3:
        k,no,yes = model['nodes'][node-3]
        node = yes if x>>k & 1 else no
    return 'NY?'[node]


def grow(log,reply,declines):
    evidence = {x:y for x,y in log if y is not None}
    used = set(evidence)
    support,bins,events = refine(evidence,0)
    start = events
    trace,states = [],{}
    for budget in BUDGETS:
        while len(trace)<budget:
            step = len(trace)
            request,purpose = ask(bins,support,step,used)
            graph = build(request)
            x = paths(graph,(0,1))
            if x!=closure(request) or x in used:
                raise ValueError('Unexpected graph projection')
            used.add(x)
            y = None if step in declines else reply(graph,(0,1))
            events = []
            if y is not None:
                evidence[x] = y
                support,bins,events = refine(evidence,support)
            trace.append(dict(request=hex(request),actual=hex(x),purpose=purpose,answer=y,
                              events=events,links=len(graph.edges)))
        states[budget] = diagram(bins,support)
    return start,trace,states


def greedy(data):
    """Greedy Gini tree with deterministic ties and pure leaves."""
    rows = list(data)
    cols = [sum(1<<j for j,x in enumerate(rows) if x>>i&1) for i in range(258)]
    yes = sum(1<<i for i,x in enumerate(rows) if data[x])
    nodes = []
    def split(bucket):
        n = bucket.bit_count()
        pos = (bucket&yes).bit_count()
        if not pos or pos==n:
            return int(bool(pos))
        best = None
        for i,col in enumerate(cols):
            right = bucket & col
            m = right.bit_count()
            if m in (0,n):
                continue
            p = (right&yes).bit_count()
            score = (p*n-pos*m)**2/(m*(n-m))
            if best is None or score>best[0]:
                best = score,i,right
        if best is None:
            return 2
        _,i,right = best
        low,high = split(bucket^right),split(right)
        nodes.append((i,low,high))
        return len(nodes)+2
    root = split((1<<len(rows))-1) if rows else 2
    return dict(root=root,nodes=nodes,features=sorted({i for i,_,_ in nodes}))
