"""Offline tests. These synthetic timings and answers are separate from the cloud run."""
import json
import unittest

from compare_experts import analyse, grade, validate_manifest
from experts import ARMS, FIXTURE, QUESTIONS, schedule


class ExpertTest(unittest.TestCase):
    def rows(self):
        for mode, rep, name, k, prompt, ids in schedule():
            if mode == "warmup":
                continue
            if mode == "replay":
                self.assertEqual(ids, FIXTURE[name]["tokens"][:-1])
                tokens = FIXTURE[name]["tokens"].copy()
                if k < 8:
                    tokens[1] += 1
                yield dict(mode=mode, repeat=rep, name=name, experts=k, stop="replay",
                           first_ms=10, decode_ms=k*100, shared_bytes=819182448,
                           expert_bytes=k*92012544, ids=tokens)
            else:
                expected = QUESTIONS[name][2]
                text = expected if isinstance(expected, str) else json.dumps(expected)
                yield dict(mode=mode, repeat=rep, name=name, experts=k, stop="eog",
                           ids=[12], response=text)

    def test_replay_is_separate_from_grading(self):
        summary = analyse(list(self.rows())[::-1])
        self.assertEqual(summary[4]["medians"]["decode_ratio"], 2)
        self.assertAlmostEqual(summary[4]["medians"]["request_ratio"], 810/410)
        self.assertEqual(summary[4]["faster"], 9)
        self.assertEqual(sum(summary[4]["top1_matches"].values()), 72)
        self.assertEqual(summary[4]["positions"], 75)
        self.assertEqual(summary[4]["passed"], 9)

    def test_order_balanced(self):
        for name in FIXTURE:
            series = [k for m, _, task, k, _, _ in schedule() if task == name and m == "replay"]
            for i in range(3):
                self.assertCountEqual(series[i::3], ARMS)

    def test_changed_fixture(self):
        from unittest.mock import patch
        info = dict(questions=json.loads(json.dumps(QUESTIONS)), experts=list(ARMS),
                    answer_limit=32, replay_tokens=25, source_sha256={"experts.py": "ok"})
        with patch("compare_experts.digest", return_value="ok"):
            with self.assertRaisesRegex(ValueError, "replay.json"):
                validate_manifest(info)
        info["questions"] = {}
        with self.assertRaisesRegex(ValueError, "questions"):
            validate_manifest(info)

    def test_grading(self):
        self.assertTrue(grade("Ada", " ADA\n", "eog"))
        self.assertTrue(grade({"a": 1, "b": 2}, '{"b":2, "a":1}', "eog"))
        self.assertFalse(grade("2", "2.5", "eog"))
        self.assertFalse(grade("2", "2", "limit"))
        self.assertFalse(grade([1], "[true]", "eog"))
        self.assertFalse(grade({"x": 2}, '{"x":1,"x":2}', "eog"))
        self.assertFalse(grade([1], "Here is [1]", "eog"))

    def test_incomplete_and_corrupt(self):
        rows = list(self.rows())
        for bad in (rows[1:], rows + rows[:1], [dict(rows[0], ids=[0]*25)] + rows[1:],
                    [dict(rows[0], decode_ms=float("nan"))] + rows[1:],
                    [dict(rows[0], expert_bytes=0)] + rows[1:]):
            with self.assertRaises(ValueError):
                analyse(bad)
