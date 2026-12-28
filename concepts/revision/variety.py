"""Identify rules by asking a teacher about new, learner-supplied graphs."""
import json
import random
import sys
from pathlib import Path
from time import perf_counter_ns

from generate import SHORT, generate, reach, scene
from learn import ONES, N, Space, expression, fit
from reason import Graph, indices, RULES
from study import totals

CHECKS = ('prefix', '32', '48', '64')
ARMS = ('one', 'many', 'simple')


def cases(manifest):
    yield from generate(manifest)
    rng = random.Random(manifest)
    for i in range(12):
        rules = rng.sample(SHORT, 4)
        yield dict(name=f'triple-{i+1:02d}', kind='triple', rules=rules,
                   train=scene(rng, 'train', 15, 'double', rules),
                   test=scene(rng, 'test', 16, 'double', rules))


def neutral(row):
    return Graph(tuple(str(i) for i in range(len(row['nodes']))), frozenset(map(tuple, row['edges'])))


def extra(i):
    rng = random.Random(6700+i)
    edges = frozenset((a, t, b) for a in range(15) for b in range(15) if a != b
                      for t in (1, 2, 3) if rng.random() < (.09 if i < 2 else .15))
    return Graph(tuple(map(str, range(15))), edges)


def teacher(row, graphs):
    # Cache component reachability. Only the response to the requested pair is returned.
    paths = {}
    def reply(i, pair):
        if i not in paths:
            g = graphs[i]
            pairs = {(a,b) for a in range(len(g.nodes)) for b in range(len(g.nodes)) if a != b}
            paths[i] = [reach(g.edges, r, pairs) for r in row['rules']]
        a, *others = [pair in s for s in paths[i]]
        if row['kind'] == 'negated':
            return not a
        if row['kind'] == 'either':
            return a or others[0]
        return a and not (others and all(others))
    return reply


def prefix(graph, reply):
    log = []
    class Limit(Exception):
        pass
    def ask(pair):
        if len(log) == 24:
            raise Limit
        y = reply(0, pair)
        log.append((0, pair, y))
        return y
    try:
        fit(graph, ask, 'repair')
    except Limit:
        pass
    return log


class Candidates:
    """Compact viable old programs and synthesize blocks of two-way exclusions."""
    def __init__(self, train, log, nested):
        self.old = tuple(indices(train.learn((p, y) for _, p, y in log)))
        self.full = (1 << len(self.old)) - 1
        self.blocks = {}
        if not nested:
            return
        # Each positive requires P. Negatives with P require both Q and R.
        pos = [train.yes[p] & ONES for _, p, y in log if y]
        neg = [train.yes[p] & ONES for _, p, y in log if not y]
        roots = ONES
        for s in pos:
            roots &= s
        offset = len(self.old)
        for p in indices(roots):
            allowed = ONES ^ (1 << p)
            for s in neg:
                if s >> p & 1:
                    allowed &= s
            blocks = {}
            for q in indices(allowed):
                rs = allowed & ~((1 << (q+1))-1)
                for s in pos:
                    if s >> q & 1:
                        rs &= ~s
                if rs:
                    blocks[q] = (offset, rs)
                    self.full |= rs << offset
                    offset += N
            if blocks:
                self.blocks[p] = blocks

    def votes(self, row):
        result = sum(1 << j for j, i in enumerate(self.old) if row >> i & 1)
        short = row & ONES
        for p, blocks in self.blocks.items():
            if short >> p & 1:
                for q, (offset, rs) in blocks.items():
                    result |= (rs & ~short if short >> q & 1 else rs) << offset
        return result

    def describe(self, mask):
        if mask.bit_count() != 1:
            return None
        i = mask.bit_length()-1
        if i < len(self.old):
            return expression(self.old[i])
        for p, blocks in self.blocks.items():
            for q, (k, rs) in blocks.items():
                if k <= i < k+N:
                    return ('double', RULES[p], RULES[q], RULES[i-k])
        raise ValueError('No such program')


def learn(tables, reply, initial, nested):
    log = list(initial)
    space = Candidates(tables[0], log, nested)
    mask = space.full
    votes = {(i,p): space.votes(v) for i,t in enumerate(tables) for p,v in t.yes.items()}
    for i,p,y in log:
        if votes.pop((i,p)) != (mask if y else 0):
            raise ValueError('Inconsistent synthesis')
    points = {}
    probes = 0
    for key in CHECKS:
        budget = len(initial) if key == 'prefix' else int(key)
        while len(log) < budget and mask and votes:
            size = mask.bit_count()
            best = 0
            if size > 1:
                for pair, bits in votes.items():
                    n = (mask & bits).bit_count()
                    if min(n, size-n) > best:
                        best, choice = min(n, size-n), pair
            if best == 0:
                def rank(key):
                    j,p = key
                    return (bool(votes[key] & mask) == (probes % 3 != 2),
                            (tables[j].yes[p] & ONES).bit_count())
                choice = max(votes, key=rank)
                probes += 1
            i, p = choice
            y = reply(i, p)
            log.append((i, p, y))
            bits = votes.pop(choice)
            mask &= bits if y else ~bits
        points[key] = (len(log), mask)
    return log, points, space


def judge(test, gold, exc, space, state):
    n, mask = state
    def decide(row):
        if not mask:
            return 'B'
        yes = space.votes(row) & mask
        return 'Y' if yes == mask else '?' if yes else 'N'
    labels = {p:decide(row) for p,row in test.yes.items()}
    def count(items):
        return dict(tp=sum(labels[p]=='Y' and p in gold for p in items),
                    fp=sum(labels[p]=='Y' and p not in gold for p in items),
                    tn=sum(labels[p]=='N' and p not in gold for p in items),
                    fn=sum(labels[p]=='N' and p in gold for p in items),
                    blocked=sum(labels[p]=='B' for p in items), unknown=sum(labels[p]=='?' for p in items))
    c = count(labels)
    return dict(**c, questions=n, left=mask.bit_count(), rule=space.describe(mask),
                predictions=''.join(labels.values()), exceptions=count(exc),
                balanced=(c['tp']/len(gold) + c['tn']/(len(labels)-len(gold)))/2)


def evaluate(row, extras, extra_tables):
    graphs = [neutral(row['train']), *extras]
    reply = teacher(row, graphs)
    first = prefix(graphs[0], reply)
    train = Space(graphs[0], True)
    states = {}
    for m in ARMS:
        tables = [train] if m=='one' else [train, *extra_tables]
        start = perf_counter_ns()
        states[m] = (*learn(tables, reply, first, m!='simple'), (perf_counter_ns()-start)/1e6)
    test = Space(neutral(row['test']), True)
    ys, exc = [set(map(tuple, row['test'][key])) for key in ('yes', 'exceptions')]
    out = {}
    for m,(log, points, space, ms) in states.items():
        out[m] = dict(log=log, selection_ms=round(ms, 3),
                      points={k:judge(test, ys, exc, space, s) for k,s in points.items()})
    return dict(name=row['name'], kind=row['kind'], methods=out)


def summarize(rows):
    summary = {}
    for group in ('all','covered','unless','double','triple','path','either','negated','long'):
        subset = [r for r in rows if group in ('all',r['kind']) or (group=='covered' and r['kind']!='triple')]
        summary[group] = {m:{k:totals([r['methods'][m]['points'][k] for r in subset])
                             for k in CHECKS} for m in ARMS}
        for m in ARMS:
            for v in summary[group][m].values():
                del v['repairs'], v['recovered']
    return summary


if __name__ == '__main__':
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=False)
    manifest = Path(__file__).with_name('followup.sha256').read_bytes()
    extras = [extra(i) for i in range(4)]
    tables = [Space(g, True) for g in extras]
    rows = []
    with (out/'subjects.jsonl').open('w') as a, (out/'results.jsonl').open('w') as b:
        for row in cases(manifest):
            print(json.dumps(row, separators=(',', ':')), file=a, flush=True)
            result = evaluate(row, extras, tables)
            print(json.dumps(result, separators=(',', ':')), file=b, flush=True)
            rows.append(result)
    scores = summarize(rows)
    (out/'scores.json').write_text(json.dumps(scores, separators=(',', ':'))+'\n')
    for k in ('covered', 'triple'):
        for m in ARMS:
            print(k,m,scores[k][m]['64'])
