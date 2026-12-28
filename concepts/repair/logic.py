"""Exact rule sets represented by route choices and constraints on missing paths."""
from dataclasses import dataclass
from random import Random

from expand import PROGRAMS, INCIDENCE
from reason import Graph, RULES, STEPS, indices

ALL = (1 << len(RULES)) - 1
ROOTS = tuple(sum(1 << i for i in ids) for ids in PROGRAMS)
BUDGETS = (0, 8, 16, 32, 48)


def paths(graph, pair):
    """Encode all one-to-three-step walks from a to b using the actual edges."""
    a,b = pair
    adj = [[] for _ in graph.nodes]
    for u,t,v in graph.edges:
        adj[u].append((2*t-2,v))
        adj[v].append((2*t-1,u))
    suffix = [int(i==b) for i in range(len(adj))]
    result, offset, size = 0,0,1
    for _ in range(3):
        new = [0]*len(adj)
        for i,row in enumerate(adj):
            for t,v in row:
                new[i] |= suffix[v] << (t*size)
        result |= new[a] << offset
        suffix = new
        size *= 6
        offset += size
    return result


def build(mask):
    """Share prefix and suffix nodes, placing all requested paths on one pair."""
    edges = set()
    def link(a,t,b):
        edges.add((a,t,b) if t>0 else (b,-t,a))
    for i in indices(mask):
        rule = RULES[i]
        if len(rule)==1:
            link(0,rule[0],1)
        elif len(rule)==2:
            u = 2+STEPS.index(rule[0])
            link(0,rule[0],u)
            link(u,rule[1],1)
        else:
            u,v = 8+STEPS.index(rule[0]),14+STEPS.index(rule[2])
            link(0,rule[0],u)
            link(u,rule[1],v)
            link(v,rule[2],1)
    return Graph(tuple(map(str,range(20))),frozenset(edges))


def compact(clauses):
    """Keep only inclusion-minimal requirements. Each must contain a blocker."""
    result = []
    for c in sorted(set(clauses),key=lambda x:(x.bit_count(),x)):
        if not any(c & p == p for p in result):
            result.append(c)
    return tuple(result)


@dataclass(frozen=True)
class Family:
    routes: int
    possible: int
    needs: tuple

    @property
    def mandatory(self):
        return sum(c for c in self.needs if c.bit_count()==1)

    def vote(self,x):
        if not x & self.routes or self.possible & ~x == 0:
            return 'N'
        if any(c & x == 0 for c in self.needs):
            return 'Y'
        return '?'

    def update(self,x,y):
        if y:
            missing = self.possible & ~x
            if not self.routes & x or not missing:
                return None
            return Family(self.routes,self.possible,compact(self.needs+(missing,)))
        if not self.routes & x:
            return self
        smaller = self.possible & x
        if not smaller or any(not (c & smaller) for c in self.needs):
            return None
        return Family(self.routes, smaller, compact(c & smaller for c in self.needs))


def infer(records):
    """Every positive must have a route. Every routed negative has all blockers."""
    positive = [x for x,y in records if y is True]
    negative = [x for x,y in records if y is False]
    compatible = (1 << len(ROOTS))-1
    for x in positive:
        hit = 0
        for i in indices(x):
            hit |= INCIDENCE[i]
        compatible &= hit
    families = []
    for i in indices(compatible):
        root = ROOTS[i]
        allowed = ALL ^ root
        for x in negative:
            if root & x:
                allowed &= x
                if not allowed:
                    break
        if not allowed or any(allowed & ~x == 0 for x in positive):
            continue
        families.append(Family(root,allowed,compact([allowed]+[allowed & ~x for x in positive])))
    return families


def predict(families,x):
    if not families:
        return 'B'
    result = families[0].vote(x)
    if result=='?' or any(f.vote(x)!=result for f in families[1:]):
        return '?'
    return result


def unique(families):
    if len(families)==1 and families[0].possible==families[0].mandatory:
        f = families[0]
        return [list(indices(f.routes)),list(indices(f.possible))]
    return None


def half(mask,rng):
    bits = list(indices(mask))
    return sum(1<<i for i in rng.sample(bits,max(1,len(bits)//2)))


def proposals(families, step, method):
    rng = Random(72000+step)
    masks = [sum(1<<i for i in rng.sample(range(258),rng.randint(5,250))) for _ in range(48)]
    if method=='pool':
        return masks
    roots = 0
    common = families[0].routes
    for f in families:
        roots |= f.routes
        common &= f.routes
    aimed = []
    if len(families)>1:
        for _ in range(10):
            aimed.append(half(roots ^ common,rng))
    # A positive with a route means at least one blocker is absent. Split a
    # small unresolved requirement or ask if the known blockers suffice.
    for f in rng.sample(families,min(len(families),4)):
        if f.possible==f.mandatory:
            continue
        for i in range(7):
            route = 1 << rng.choice(list(indices(f.routes)))
            clause = next((c for c in f.needs if c.bit_count()>1),f.possible & ~f.mandatory)
            if i==0:
                aimed.append(route | f.mandatory)
            else:
                removed = half(clause,rng)
                aimed.append(route | (f.possible ^ removed))
    return (aimed + masks)[:48]


def choose(families,used,step,method):
    best = None
    for proposed in proposals(families,step,method):
        graph = build(proposed)
        x = paths(graph,(0,1))
        if x in used:
            continue
        yes = no = 0
        gain = 0
        for f in families:
            vote = f.vote(x)
            if vote=='Y':
                yes += 1
            elif vote=='N':
                no += 1
            else:
                # A no removes all missing paths. A yes creates a smaller
                # requirement. Prefer dividing an unresolved group in half.
                free = f.possible & ~f.mandatory
                absent = free & ~x
                clause = next((c for c in f.needs if c.bit_count()>1),free)
                if absent & ~clause:
                    value = .1/(1+absent.bit_count())
                else:
                    size = clause.bit_count()
                    value = 1-abs(size-2*absent.bit_count())/(size+1)
                gain += value
        if yes==len(families) or no==len(families):
            continue
        score = (min(yes,no),min(no,len(families)-no),gain,-len(graph.edges))
        if best is None or score>best[0]:
            best = score,proposed,x,graph
    return best


def learn(initial,reply,method,declines):
    families = list(initial)
    log,states,used = [],{},set()
    for budget in BUDGETS:
        while families and not unique(families) and len(log)<budget:
            step = len(log)
            item = choose(families,used,step,method)
            if item is None:
                break
            _,request,x,g = item
            used.add(x)
            y = None if step in declines else reply(g,(0,1))
            before = len(families)
            if y is not None:
                families = [new for f in families if (new:=f.update(x,y)) is not None]
            log.append(dict(request=hex(request),actual=hex(x),answer=y,links=len(g.edges),
                            before=before,after=len(families)))
        states[str(budget)] = len(log),families
    return dict(trace=log,states=states)
