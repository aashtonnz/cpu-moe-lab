import unittest

from compare_workers import compare
from workers import MODES, PROMPTS, TOKENS, REPEATS


class Workers(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(repeat=r + 1, domain=d, mode=m, first_ms=20, decode_ms=10 if m == "pool" else 20,
                          token_ids="1 " * TOKENS)
                     for r in range(REPEATS) for d in PROMPTS for m in MODES]

    def test_paired(self):
        result = compare(self.rows[::-1])
        self.assertEqual(result["medians"]["decode_ratio"], 2)
        self.assertAlmostEqual(result["medians"]["request_ratio"], 4/3)
        self.assertEqual(result["medians"]["pool_tps"], (TOKENS-1)*100)

    def test_filter_and_validate(self):
        for row in self.rows[1::2]:
            row["token_ids"] = "2 " * TOKENS
        self.assertEqual(compare(self.rows)["medians"], {})
        for rows in [self.rows[1:], self.rows + self.rows[:1], self.rows[1:] + [dict(self.rows[0], first_ms="nan")]]:
            with self.assertRaises(ValueError):
                compare(rows)
