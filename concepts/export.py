"""Build the offline single-walk teaching experiment."""
import json
import sys
from pathlib import Path

from reason import RULES, Graph, Table, minimum_cut

ROOT = Path(__file__).resolve().parent


def example(row):
    # Select a positive illustration using gold. Only training votes drive learning.
    g = Graph.read(row['test'])
    pair = max(sorted(map(tuple, row['test']['yes'])),
               key=lambda p: len(minimum_cut(g.paths(row['path'], p))))
    edges = sorted(g.edges)
    edge_id = {e:i for i,e in enumerate(edges)}
    witnesses = [[[edge_id[e] for e in proof] for proof in g.paths(rule, pair)] for rule in RULES]
    labels = set(map(tuple, row['train']['yes']))
    train = Table(Graph.read(row['train']))
    questions = [[a, b, (a,b) in labels, hex(mask)] for (a,b),mask in train.yes.items()]
    return dict(domain=row['domain'], concept=row['concept'], relations=row['relations'],
                train=row['train']['nodes'], questions=questions, test=g.nodes, pair=pair,
                edges=edges, witnesses=witnesses)


def build():
    examples = [example(row) for row in json.loads((ROOT/'independent.json').read_text())]
    payload = json.dumps(dict(examples=examples, rules=RULES), separators=(',', ':'))
    return (ROOT/'lab.html').read_text().replace('__DATA__', payload.replace('<', r'\u003c'))


if __name__ == '__main__':
    Path(sys.argv[1]).write_text(build())
