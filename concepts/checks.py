"""Offline regression checks. No model, browser or reference run required."""
import json
import unittest
from itertools import combinations
from pathlib import Path
from unittest.mock import patch

import expand
import experiment
import stress
from reason import Graph, Journal, Observation, RULES, Table, analogous, indices, minimum_cut, shape


def read(name):
    return json.loads(Path(__file__).with_name(name + '.json').read_text())


class Reasoning(unittest.TestCase):
    g = Graph(('A', 'B', 'C', 'D'), frozenset({
        (0, 1, 2), (1, 1, 2), (0, 1, 3), (1, 1, 3), (3, 2, 0)
    }))

    def test_walks(self):
        table = Table(self.g)
        for pair, mask in table.yes.items():
            self.assertEqual(list(indices(mask)),
                [i for i, rule in enumerate(RULES) if self.g.paths(rule, pair)])

    def test_split(self):
        table = Table(self.g, [(1,), (-1,)])
        p = table.question(table.full)
        self.assertEqual(p, (0, 2))
        self.assertEqual(table.predict(3, p), 'unknown')
        self.assertEqual(table.predict(3, (0, 1)), 'no')
        log = [(p, True), (p, False)]
        self.assertEqual(table.predict(table.learn(log), p), 'conflict')
        self.assertEqual(table.predict(table.learn(log[:1]), p), 'yes')

    def test_cut(self):
        proofs = self.g.paths((1, -1), (0, 1))
        self.assertEqual(len(proofs), 2)
        self.assertEqual(len(minimum_cut(proofs)), 2)
        self.assertEqual(minimum_cut([(1, 2), (2, 3)]), (2,))
        self.assertEqual(minimum_cut([]), ())

    def test_revision(self):
        e = (0, 1, 2)
        j = Journal(self.g).add(Observation(e, False, 9, 'rumour', False))
        self.assertEqual(j.resolve(), (self.g, ()))
        fork = j.consider(e, False)
        self.assertNotIn(e, fork.edges)
        self.assertIn(e, j.resolve()[0].edges)
        live = j.add(Observation(e, False, 3, 'a', True)).add(Observation(e, True, 2, 'b', True))
        self.assertEqual(live.resolve(), (fork, ()))
        dispute = live.add(Observation(e, True, 3, 'b', True))
        self.assertEqual(dispute.resolve(), (None, (e,)))
        with self.assertRaises(ValueError):
            dispute.consider(e, True)
        self.assertEqual(dispute.add(Observation(e, True, 4, 'b', True)).resolve(), (self.g, ()))

    def test_shapes(self):
        self.assertEqual(shape((-2, 1, 2)), (1, 2, -1))
        self.assertEqual(set(analogous((-2, 1, 2))), {p for p in RULES if shape(p) == (1, 2, -1)})

    def test_unions(self):
        lib = expand.Library(self.g, 0, 'expanded')
        a = Table(self.g)
        for pair in a.yes:
            active = set(indices(a.yes[pair]))
            self.assertEqual(list(indices(lib.yes[pair])),
                [i for i, prog in enumerate(expand.PROGRAMS) if active.intersection(prog)])

    def test_audit(self):
        for k in range(9):
            samples = list(combinations(range(7), min(k, 7)))
            self.assertAlmostEqual(stress.miss(7, 2, k),
                                   sum(not {1, 4}.intersection(s) for s in samples)/len(samples))

    @patch('experiment.median_us', return_value=None)
    def test_first(self, _):
        sources = experiment.source_problems()
        self.assertEqual(sum(len(s['trace']) for s in sources), 61)
        rows = [experiment.domain(d, sources) for d in read('independent')]
        self.assertEqual(experiment.summarize(rows), read('run-scores'))

    @patch('expand.median_us', return_value=None)
    def test_second(self, _):
        memory = expand.memory_mask(experiment.source_problems())
        self.assertEqual(memory.bit_count(), 114)
        rows = [expand.evaluate(d, memory) for d in read('open')]
        self.assertEqual(expand.aggregate(rows), read('open-scores'))
        for r in rows:
            self.assertEqual(r['methods']['expanded']['points']['24']['left'], 1)

    def test_exclusions(self):
        rows = [stress.run(r, k) for k in ('four', 'negate') for r in read('open')]
        self.assertTrue(all(r['left'] and not r['exhaustive'] for r in rows))
        self.assertEqual(stress.summarize(rows), read('stress-scores'))


if __name__ == '__main__':
    unittest.main()
