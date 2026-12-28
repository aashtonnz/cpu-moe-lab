"""Exercise notebook setup without downloading weights or executing inference."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parent
NOTEBOOK = json.loads((ROOT / "stage2_cpu_colab.ipynb").read_text(encoding="utf-8"))
CELLS = {cell["id"]: compile("".join(cell["source"]), cell["id"], "exec")
         for cell in NOTEBOOK["cells"] if cell["cell_type"] == "code"}


class Colab(unittest.TestCase):
    def resources(self, total):
        meminfo = f"MemTotal: {total * 2**20} kB\nMemAvailable: {(total-1) * 2**20} kB\n"
        files = {"meminfo": meminfo, "cpu.max": "200000 100000", "memory.max": str(20 << 30),
                 "memory.stat": "file 1024\nshmem 0\n", "memory.current": "2048"}
        scope = {}
        with patch.object(Path, "is_file", lambda p: p.name in files), \
             patch.object(Path, "read_text", lambda p: files[p.name]), \
             patch("os.sched_getaffinity", return_value=set(range(8)), create=True), \
             patch("shutil.which", side_effect=lambda s: None if s == "nvidia-smi" else s), \
             contextlib.redirect_stdout(io.StringIO()):
            exec(CELLS["resources"], scope)
        return scope

    def test_low_memory_stops_early(self):
        with self.assertRaisesRegex(RuntimeError, "Insufficient system RAM"):
            self.resources(12)

    def test_cpu_quota(self):
        self.assertEqual(self.resources(32)["threads"], 2)

    def test_verified_source_and_tamper_check(self):
        scope = self.resources(32)
        with tempfile.TemporaryDirectory() as tmp, \
             patch.object(Path, "cwd", return_value=Path(tmp)), \
             patch("shutil.disk_usage") as usage, \
             patch("urllib.request.urlopen") as get, \
             contextlib.redirect_stdout(io.StringIO()):
            usage.return_value.free = 32 << 30
            get.side_effect = lambda url, timeout: io.BytesIO(
                (ROOT / url.split(scope["REVISION"]+"/")[1]).read_bytes())
            exec(CELLS["source"], scope)
            self.assertEqual(get.call_count, 4)
            (scope["work"] / "stage2.py").write_text("unexpected")
            with self.assertRaisesRegex(RuntimeError, "Unexpected contents"):
                exec(CELLS["source"], scope)

    def test_exact_pairs_only(self):
        scope = {}
        exec(CELLS["matches"], scope)
        rows = [dict(domain="code", repeat="1", k=k, token_ids=ids,
                     prefill_ms="10", decode_ms=ms)
                for k, ids, ms in [("0","1 2","40"), ("2","1 2","80"), ("4","1 9","20")]]
        table = scope["matched_comparison"](rows)
        self.assertIn("| 2 | 1/1 | 0 | 0.500 | 0.556 |", table)
        self.assertIn("| 4 | 0/1 |", table)
