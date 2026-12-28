import hashlib
import itertools
import json
from pathlib import Path
import unittest

from audit import certificate, formal
from choose import deductions, strategy
from continue81 import continued
from snapshot import snapshot
from study80 import compatible

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def rule_tables():
    # Enumerate every choice of one or more routes and any collection of
    # disjoint-from-routes obstacle sets, allowing redundant sets.
    rules = set()
    for roots in range(1,8):
        pool = [b for b in range(1,8) if not b & roots]
        for flags in itertools.product((0,1),repeat=len(pool)):
            blocks = [b for b,flag in zip(pool,flags) if flag]
            rules.add(tuple(bool(x & roots) and not any(x & b==b for b in blocks) for x in range(8)))
    return rules


class Checks(unittest.TestCase):
    def test_scorer_all_three_fact_tables(self):
        rules = rule_tables()
        for table in itertools.product((False,True),repeat=8):
            self.assertEqual(compatible(dict(bits=table,variables=[0,1,2])),table in rules)
            self.assertEqual(formal(table),table in rules)

    def test_no_false_proofs_all_three_fact_partial_tables(self):
        rules = rule_tables()
        for table in itertools.product((False,True,None),repeat=8):
            data = {i:v for i,v in enumerate(table) if v is not None}
            _,_,steps = deductions(data)
            if steps:
                self.assertTrue(certificate(list(data.items()),steps))
                self.assertFalse(any(all(t[i]==v for i,v in data.items()) for t in rules))

    def test_initially_incompatible(self):
        rec,states,_ = strategy([(0,True)],lambda *_:True,set(range(48)),True)
        self.assertEqual(rec['first'],0)
        self.assertEqual(states[0][0],'diagram')

    def test_joint_requirement(self):
        data = {1:False,2:False,3:True}
        _,_,steps = deductions(data)
        self.assertTrue(certificate(list(data.items()),steps))

    def test_blocked_together(self):
        data = {1:True,2:True,3:False}
        _,_,steps = deductions(data)
        self.assertTrue(certificate(list(data.items()),steps))

    def test_global_obstruction_never_rescued(self):
        data = {1:True,2:True,5:False,7:True}
        self.assertTrue(certificate(list(data.items()),deductions(data)[2]))

    def test_multiple_rounds(self):
        data = {3:True,5:True,2:False,4:False,9:False,8:True}
        self.assertTrue(certificate(list(data.items()),deductions(data)[2]))

    def test_reject_tampered_witness(self):
        _,_,steps = deductions({1:True,2:True,3:False})
        with self.assertRaises(AssertionError):
            certificate([(1,True),(2,True),(3,True)],steps)

    def test_missing_answers_do_not_trigger_switch(self):
        def unreachable(*args):
            self.fail('A declined query used the oracle')
        rec,_,_ = strategy([(3,None),(1,True),(2,True)],unreachable,set(range(48)),True)
        self.assertIsNone(rec['first'])
        self.assertEqual(len(rec['trace']),48)

    def test_history_after_proof_is_ignored_by_continuation(self):
        log = [(64,True),(128,True),(192,False)]
        active = dict(first=0,trace=[])
        trace,_ = continued(log,lambda *_:False,set(range(0,48,4)),active)
        self.assertEqual(sum(q['answer'] is not None for q in trace['trace']),36)

    def test_manifest(self):
        for m in ['growth/lock','questions/lock','questions/probe','switch/lock','switch/branch']:
            for line in (HERE.parent/(m+'.sha256')).read_text().splitlines():
                digest,path = line.split()
                self.assertEqual(hashlib.sha256((ROOT/path).read_bytes()).hexdigest(),digest,path)

    @unittest.skipUnless((ROOT/'stage2-runs/switch/branch/scores.json').exists(),'Archive only')
    def test_snapshot(self):
        self.assertEqual(json.loads((HERE/'scores.json').read_text()),snapshot(ROOT/'stage2-runs/switch'))


if __name__=='__main__':
    unittest.main()
