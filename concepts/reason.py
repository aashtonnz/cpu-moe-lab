"""Finite relational rule learning with integer bit sets and immutable graph snapshots."""
from dataclasses import dataclass
from itertools import product, permutations
from typing import NamedTuple

STEPS=(1,-1,2,-2,3,-3)
RULES=tuple(path for n in (1,2,3) for path in product(STEPS,repeat=n))
SHAPES=((1,1),(1,-1),(1,2),(1,2,1),(1,2,3),(1,1,1))


def indices(mask):
    while mask:
        bit=mask & -mask
        yield bit.bit_length()-1
        mask^=bit


def shape(path):
    roles={}
    result=[]
    for step in path:
        sign=1 if step>0 else -1
        if abs(step) not in roles:
            roles[abs(step)]=sign*(len(roles)+1)
        result.append(sign*roles[abs(step)])
    return tuple(result)


def analogous(path):
    return tuple(sorted({tuple(mapping[abs(x)-1]*flips[abs(x)-1]*(1 if x>0 else -1)
                              for x in path)
                         for mapping in permutations((1,2,3)) for flips in product((1,-1),repeat=3)}))


@dataclass(frozen=True)
class Graph:
    nodes: tuple
    edges: frozenset

    def __post_init__(self):
        if (type(self.nodes)!=tuple or type(self.edges)!=frozenset or len(self.nodes)<2 or
            len(set(self.nodes))!=len(self.nodes) or not all(isinstance(n,str) and n for n in self.nodes)):
            raise ValueError('Expected unique named objects and immutable links')
        for edge in self.edges:
            self.validate(edge)

    @classmethod
    def read(cls,row):
        edges=frozenset(map(tuple,row['edges']))
        if len(edges)!=len(row['edges']):
            raise ValueError('Duplicate edge')
        return cls(tuple(row['nodes']),edges)

    def validate(self,edge):
        a,t,b=edge
        if (not all(type(i)==int for i in edge) or not 1<=t<=3 or
            not 0<=a<len(self.nodes) or not 0<=b<len(self.nodes) or a==b):
            raise ValueError('Invalid link')

    def edit(self,edge,present):
        self.validate(edge)
        if type(present)!=bool:
            raise ValueError('Need a Boolean update')
        return Graph(self.nodes,self.edges|{edge} if present else self.edges-{edge})

    def adjacency(self):
        adj={r:[0]*len(self.nodes) for r in STEPS}
        for u,t,v in self.edges:
            adj[t][u]|=1<<v
            adj[-t][v]|=1<<u
        return adj

    def paths(self,rule,pair):
        """List witnesses as tuples of the underlying forward edges."""
        u,v=pair
        adj=self.adjacency()
        def walk(node,steps,proof):
            if not steps:
                if node==v:
                    yield proof
                return
            r=steps[0]
            for z in indices(adj[r][node]):
                edge=(node,r,z) if r>0 else (z,-r,node)
                yield from walk(z,steps[1:],proof+(edge,))
        return tuple(walk(u,rule,()))


class Table:
    """A bit in each pair's mask marks one rule predicting yes."""
    def __init__(self,graph,rules=RULES):
        self.rules=tuple(rules)
        if not self.rules or any(r not in RULES for r in self.rules):
            raise ValueError('Expected nonempty path library')
        self.full=(1<<len(self.rules))-1
        nodes=range(len(graph.nodes))
        self.yes={(a,b):0 for a in nodes for b in nodes if a!=b}
        adj=graph.adjacency()
        prefixes={():tuple(1<<n for n in nodes)}
        def solve(path):
            if path not in prefixes:
                step=adj[path[-1]]
                results=[]
                for group in solve(path[:-1]):
                    reached=0
                    for n in indices(group):
                        reached|=step[n]
                    results.append(reached)
                prefixes[path]=tuple(results)
            return prefixes[path]
        for i,rule in enumerate(self.rules):
            for u,reached in enumerate(solve(rule)):
                for v in indices(reached & ~(1<<u)):
                    self.yes[u,v]|=1<<i

    def update(self,mask,pair,value):
        if type(value)!=bool:
            raise ValueError('Labels must be boolean')
        y=self.yes[pair]
        return mask & (y if value else self.full^y)

    def learn(self,records):
        mask=self.full
        for pair,label in records:
            mask=self.update(mask,pair,label)
        return mask

    def question(self,mask):
        best=None
        score=0
        total=mask.bit_count()
        for pair,yes in self.yes.items():
            n=(yes & mask).bit_count()
            split=min(n,total-n)
            if split>score:
                score=split
                best=pair
        return best

    def predict(self,mask,pair):
        if not mask:
            return 'conflict'
        positive=mask & self.yes[pair]
        if positive==mask:
            return 'yes'
        if not positive:
            return 'no'
        return 'unknown'


def minimum_cut(proofs):
    """Find a smallest set of edges meeting every witness on a small graph."""
    remaining={frozenset(p) for p in proofs}
    if not remaining:
        return ()
    best=set().union(*remaining)
    def visit(left,chosen):
        nonlocal best
        if not left:
            if len(chosen)<len(best):
                best=chosen
            return
        if len(chosen)+1>=len(best):
            return
        # The next deleted edge must occur in an as-yet unbroken path.
        branch=min(left,key=lambda p:(len(p),sorted(p)))
        for e in sorted(branch):
            visit([p for p in left if e not in p],chosen|{e})
    visit(remaining,set())
    return tuple(sorted(best))


class Observation(NamedTuple):
    edge:tuple
    present:bool
    revision:int
    source:str
    verified:bool


@dataclass(frozen=True)
class Journal:
    """Baseline is trusted at revision zero. Reports lack write authority."""
    base:Graph
    entries:tuple=()

    def add(self,event):
        self.base.validate(event.edge)
        if (type(event.revision)!=int or event.revision<=0 or type(event.present)!=bool
              or type(event.verified)!=bool or not event.source):
            raise ValueError('Malformed observation')
        return Journal(self.base,self.entries+(event,))

    def resolve(self):
        states={}
        for event in self.entries:
            if not event.verified:
                continue
            rev,values=states.get(event.edge,(0,set()))
            if event.revision>rev:
                states[event.edge]=(event.revision,{event.present})
            elif event.revision==rev:
                values.add(event.present)
        conflicts=tuple(sorted(e for e,(_,v) in states.items() if len(v)>1))
        if conflicts:
            return None,conflicts
        graph=self.base
        for edge,(_,values) in states.items():
            graph=graph.edit(edge,next(iter(values)))
        return graph,()

    def consider(self,edge,present):
        graph,conflict=self.resolve()
        if conflict:
            raise ValueError('Conflicting verified evidence')
        return graph.edit(edge,present)
