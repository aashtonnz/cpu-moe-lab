"""Generate fresh controlled subjects. No imports from the learner."""
import hashlib
import json
import random
from itertools import product
from pathlib import Path

SHORT = tuple(p for k in (1, 2, 3) for p in product((1, -1, 2, -2, 3, -3), repeat=k))
GROUPS = {'path': 6, 'either': 6, 'long': 6, 'negated': 6, 'unless': 12, 'double': 12}


def reach(edges, rule, pairs):
    frontier = {(a, a) for a, _ in pairs}
    for step in rule:
        links = [(x, y) if step > 0 else (y, x) for x, t, y in edges if t == abs(step)]
        frontier = {(s, y) for s, z in frontier for x, y in links if z == x}
    return pairs & frontier


def scene(rng, prefix, n, kind, rules):
    pairs = {(a, b) for a in range(n) for b in range(n) if a != b}
    for attempt in range(10000):
        edges = [(a, t, b) for a, b in sorted(pairs) for t in (1, 2, 3) if rng.random() < .09]
        masks = [reach(edges, rule, pairs) for rule in rules]
        pos = masks[0]
        exc = set()
        if kind == 'either':
            if not (pos - masks[1] and masks[1] - pos):
                continue
            pos = pos | masks[1]
        elif kind == 'negated':
            pos = pairs - pos
        elif kind in ('unless', 'double'):
            exc = set.intersection(*masks)
            if not 1 <= len(exc) <= n - 11:
                continue
            pos = pos - exc
        if 8 <= len(pos) <= len(pairs) - 8:
            return dict(nodes=[prefix + str(i) for i in range(n)], edges=edges,
                        yes=sorted(pos), exceptions=sorted(exc), draws=attempt + 1)
    raise ValueError('Graph sampling limit')


def generate(manifest):
    seed = int(hashlib.sha256(manifest).hexdigest()[:16], 16)
    rng = random.Random(seed)
    for kind, count in GROUPS.items():
        for i in range(count):
            name = f'{kind}-{i+1:02d}'
            k = {'double': 3, 'unless': 2, 'either': 2}.get(kind, 1)
            rules = rng.sample(SHORT, k)
            if kind == 'long':
                rules = [tuple(rng.choices((1, -1, 2, -2, 3, -3), k=4))]
            yield dict(name=name, kind=kind, rules=rules,
                       train=scene(rng, name+'-a', 15, kind, rules),
                       test=scene(rng, name+'-b', 16, kind, rules))


if __name__ == '__main__':
    for row in generate(Path(__file__).with_name('lock.sha256').read_bytes()):
        print(json.dumps(row, separators=(',', ':')))
