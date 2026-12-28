"""Offline notebook checks. Run with python -m unittest in the repo root."""
import contextlib
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

cells = json.loads(Path("stage1_cpu_llm_validation.ipynb").read_text())["cells"]
source = ["".join(c["source"]) for c in cells]


class Stage1(unittest.TestCase):
    def setUp(self):
        for i, cell in enumerate(source[1:], 2):
            compile(cell, f"cell {i}", "exec")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        ns = self.ns = dict(RESULTS_DIR=Path(tmp.name), RUN_TEST_1=False, RUN_TEST_2=False,
                            ALLOW_GENERATED_PYTHON=False)
        with contextlib.redirect_stdout(io.StringIO()):
            exec(source[1].split("def detect_hardware")[0].split("# ---- Model Profiles ----")[1], ns)
            for i in (3, 4, 5):
                exec(source[i], ns)
            exec(source[6].split("if TEST1_RESULTS is not None")[0], ns)
        profile = ns["ACTIVE_PROFILE"] = ns["PROFILES"]["pro_l4_a100"]
        self.a = ns["TEST1_RESULTS"] = dict(profile_key=profile["profile_key"], model_name=profile["model_name"],
            coding_enabled=True, safe_quant_found=True, min_safe_bpw=3.2,
            quants=[dict(effective_bpw=3.2, overall_pass_rate=.9, loop_rate=0, matched_quant="IQ3_XS")])
        trace = [[[i] for i in range(12)]]
        fan = ns["compute_expert_fanout"](trace, top_k=1)
        self.b = ns["TEST2_RESULTS"] = dict(model_id=profile["hf_model_id"], overall_fanout=fan,
            domain_fanouts={"code": fan}, router_aware_pruning={"recommended_reduction_pct": 20},
            real_draft_acceptance={"4": {"alpha": .5, "mean_accepted_per_pass": 3.0}})

    def forecast(self):
        return self.ns["build_roofline_forecast"](self.a, self.b, self.ns["ACTIVE_PROFILE"])

    def test_observed(self):
        rows, meta = self.forecast()
        self.assertEqual(meta["tokens_per_pass"], 3)
        self.assertEqual((meta["f5"], meta["f7"]), (5, 7))
        self.assertEqual(len(rows), 4)
        self.assertAlmostEqual(rows[0]["Scen A GB/pass"], 3.3*(.1*4.5 + .9*5*3.2)/8 + .256, places=4)

    def test_assumed(self):
        self.b["real_draft_acceptance"] = None
        _, meta = self.forecast()
        self.assertIn("assumed", meta["yield_source"])
        self.assertEqual(meta["tokens_per_pass"], round(sum(.55**i for i in range(5)), 3))

    def test_incomplete(self):
        self.a["safe_quant_found"] = False
        verdict = self.ns["compute_verdict"]
        meta = self.forecast()[1]
        self.assertEqual(verdict(self.a, self.b, meta)["overall"], "NO-GO")
        self.a["coding_enabled"] = False
        self.assertIn("PRELIMINARY", verdict(self.a, self.b, meta)["overall"])
        with self.assertRaises(RuntimeError):
            self.ns["_run_python_tests"]("pass", "")

    def test_mixed_models(self):
        self.b["model_id"] = "other"
        with self.assertRaises(ValueError):
            self.forecast()

    def test_outputs(self):
        directory = self.ns["RESULTS_DIR"]
        with contextlib.redirect_stdout(io.StringIO()):
            exec(source[6], self.ns)
            exec(source[7].replace('Path("stage1_results.zip")', 'RESULTS_DIR.parent / (RESULTS_DIR.name + ".zip")'), self.ns)
        archive = self.ns["zip_path"]
        self.addCleanup(archive.unlink)
        with zipfile.ZipFile(archive) as z:
            self.assertEqual(len(z.namelist()), 3)
            self.assertEqual(json.loads(z.read("stage1_verdict.json"))["meta"]["tokens_per_pass"], 3)
