"""Synthetic timing and output checks, no model required."""
import unittest

import prefix


class Prefix(unittest.TestCase):
    def setUp(self):
        self.rows = []
        for mode in prefix.MODES:
            for pos, domain in enumerate(prefix.DOMAINS, 1):
                hit = mode == "reuse" and pos > 1
                self.rows.append(dict(repeat=1, mode=mode, position=pos, domain=domain,
                                      prompt_tokens=25, prefix_tokens=10, reused_tokens=10 if hit else 0,
                                      first_ms=20 if hit else 50, decode_ms=50, token_ids="1 2 3 "))

    def test_full_session_includes_first_request(self):
        stats = prefix.analyse(self.rows[::-1], 3, 1)["split"]
        self.assertEqual(stats["exact_requests"], 3)
        self.assertEqual(stats["followup_first_ms"]["pairs"], 2)
        self.assertAlmostEqual(stats["followup_first_ms"]["median_fraction_saved"], .6)
        self.assertAlmostEqual(stats["session_ms"]["median_fraction_saved"], .2)

    def test_token_mismatch_excludes_session_only_for_affected_reference(self):
        self.rows[1]["token_ids"] = "1 4 3"
        result = prefix.analyse(self.rows, 3, 1)
        self.assertEqual(result["whole"]["session_ms"], {"pairs": 0})
        self.assertEqual(result["whole"]["followup_first_ms"]["pairs"], 1)
        self.assertEqual(result["whole"]["mismatches"][0]["first_difference"], 2)
        self.assertEqual(result["split"]["session_ms"]["pairs"], 1)

    def test_reject_invalid_rows(self):
        for bad in [dict(reused_tokens=0), dict(domain="code"), dict(prompt_tokens=26),
                    dict(first_ms="nan"), dict(decode_ms=0), dict(token_ids="1 2")]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                prefix.analyse(self.rows[:-1] + [dict(self.rows[-1], **bad)], 3, 1)
        for bad in [self.rows[1:], self.rows + self.rows[:1]]:
            with self.assertRaises(ValueError):
                prefix.analyse(bad, 3, 1)
