import tempfile
import unittest
from pathlib import Path

import stage2


class Stage2(unittest.TestCase):
    def setUp(self):
        # Five timed tokens plus one from prompt processing. Speculation saves
        # one target pass but this synthetic drafter consumes all the savings.
        self.rows = [dict(repeat=1, domain=d, k=k, prompt_tokens=20, prefill_ms=10,
                          decode_ms=100 if not k else 120, verify_ms=100 if not k else 80,
                          draft_ms=40 if k else 0, passes=4 if k else 5,
                          proposed=4 if k else 0, accepted=int(bool(k)), peak_kib=1024,
                          token_ids="1 2 3 4 5 6") for d in stage2.DOMAINS for k in stage2.WIDTHS]

    def test_accounting(self):
        result = stage2.analyse(self.rows[::-1], 6, 1)
        self.assertEqual(result[0]["decode_tps_median"], 50)
        self.assertAlmostEqual(result[0]["request_tps_median"], 6000/110)
        self.assertAlmostEqual(result[2]["paired_decode_ratio_median"], 100/120)
        self.assertEqual(result[2]["output_per_pass"], 1.25)
        self.assertEqual(result[2]["acceptance"], .25)
        self.assertEqual(result[2]["draft_ms_per_pass"], 10)

    def test_output_divergence(self):
        self.rows[-1]["token_ids"] = "1 2 3 4 5 8"
        result = stage2.analyse(self.rows, 6, 1)
        self.assertEqual(result[4]["matching_outputs"], 2)
        self.assertEqual(result[2]["matching_outputs"], 3)

    def test_reject_bad_data(self):
        for rows in [self.rows[1:], self.rows + self.rows[:1],
                     self.rows[:-1] + [dict(self.rows[-1], accepted=2)],
                     self.rows[:-1] + [dict(self.rows[-1], prompt_tokens=21)]]:
            with self.assertRaises(ValueError):
                stage2.analyse(rows, 6, 1)

    def test_wrong_model_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.gguf"
            path.write_bytes(b"wrong")
            with self.assertRaises(ValueError):
                stage2.prepare(path.parent, ("repo", "ref", path.name, 5, "bad"), True)
            self.assertEqual(path.read_bytes(), b"wrong")

    def test_resume(self):
        import hashlib
        import io
        from unittest.mock import patch

        spec = ("repo", "rev", "test.gguf", 5, hashlib.sha256(b"abcde").hexdigest())
        with tempfile.TemporaryDirectory() as tmp:
            part = Path(tmp) / "test.gguf.part"
            part.write_bytes(b"ab")
            with patch("stage2.urllib.request.urlopen") as fetch:
                res = fetch.return_value = io.BytesIO(b"abcde")
                res.status = 200
                with self.assertRaises(OSError):
                    stage2.prepare(Path(tmp), spec, True)
                self.assertEqual(part.read_bytes(), b"ab")
                res = fetch.return_value = io.BytesIO(b"cde")
                res.status = 206
                res.headers = {"Content-Range": "bytes 2-4/5"}
                path = stage2.prepare(Path(tmp), spec, True)
                self.assertEqual(fetch.call_args.args[0].get_header("Range"), "bytes=2-4")
                self.assertEqual(path.read_bytes(), b"abcde")

    def test_archive_excludes_unrelated_files(self):
        import csv
        import zipfile
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "run.json").write_text("{}")
            (folder / "unrelated").write_text("extra")
            with (folder / "trials.csv").open("w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=list(self.rows[0]))
                writer.writeheader()
                writer.writerows(self.rows)
            stage2.save_results(folder, 6, 1)
            with zipfile.ZipFile(folder / "stage2_results.zip") as z:
                self.assertEqual(set(z.namelist()), {"trials.csv", "summary.json", "run.json", "report.md"})
                self.assertIn("50.00", z.read("report.md").decode())

    def test_probe_reports_median(self):
        from unittest.mock import patch

        with patch("stage2.subprocess.check_output", return_value="1\n3\n2\n4\n20\n5\n6\n"):
            self.assertEqual(stage2.read_probe(Path("cpu-moe"), 3)["median_gb_s"], 4)
        with patch("stage2.subprocess.check_output", return_value="1\n2\n"):
            with self.assertRaises(ValueError):
                stage2.read_probe(Path("cpu-moe"), 3)
