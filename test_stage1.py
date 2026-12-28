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

    def test_busy_port(self):
        import socket
        import sys
        # Stand-in for llama-server. Serve health on the port passed by the notebook.
        binary = self.ns["RESULTS_DIR"] / "fake-server"
        binary.write_text(f"#!{sys.executable}\n" + """
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200 if self.path == '/health' else 404)
        self.end_headers()
HTTPServer(('127.0.0.1', int(sys.argv[-1])), Handler).serve_forever()
""")
        binary.chmod(0o700)
        with socket.socket() as busy:
            busy.bind(("127.0.0.1", 0))
            busy.listen()
            port = busy.getsockname()[1]
            ctx = self.ns["LlamaServerContext"](str(binary), "dummy", port=port)
            ctx.log_path = binary.with_suffix(".log")
            with ctx as server:
                self.assertNotEqual(server.port, port)
                self.assertIsNone(server.proc.poll())
            self.assertIsNotNone(ctx.proc.poll())
            self.assertTrue(ctx._log_fh.closed)

    def test_failed_start_keeps_weights(self):
        directory = self.ns["RESULTS_DIR"]
        weights = directory / "test.gguf"
        weights.write_bytes(b"test")
        self.ns.update(HF_TOKEN="", LLAMA_SERVER_BIN=str(directory / "missing"), SERVER_PORT=0,
                       CLEANUP_GGUF_AFTER_RUN=True,
                       resolve_gguf_files=lambda *a, **kw: (str(weights), [str(weights)], 4, 4, "Q4", "stub"))
        with self.assertRaises(FileNotFoundError):
            self.ns["run_test_1"]()
        self.assertTrue(weights.exists())

    def test_memory_before_loading(self):
        check = self.ns["check_router_memory"]
        with self.assertRaisesRegex(RuntimeError, "18 GiB"):
            check(self.ns["ACTIVE_PROFILE"], 13.5)
        check(self.ns["ACTIVE_PROFILE"], 21.0)
        check(self.ns["PROFILES"]["t4_free"], 13.5)

    def test_detect_unconverted_expert(self):
        from types import SimpleNamespace as Obj
        class FourBit:
            pass

        def layer():
            return Obj(mlp=Obj(experts=[Obj(gate_proj=FourBit(), up_proj=FourBit(), down_proj=FourBit())]))

        target = Obj(config=Obj(num_experts=1), model=Obj(layers=[layer(), layer()]))
        check = self.ns["check_qwen_experts"]
        self.assertEqual(check(target, FourBit), 6)
        target.model.layers[-1].mlp.experts[0].down_proj = object()
        with self.assertRaisesRegex(RuntimeError, "down_proj"):
            check(target, FourBit)

    def test_router_allocator_is_child_only(self):
        parent = {"PYTORCH_CUDA_ALLOC_CONF": "backend:cudaMallocAsync",
                  "HF_ENABLE_PARALLEL_LOADING": "true", "HF_HOME": "/test-cache"}
        original = parent.copy()
        child = self.ns["router_worker_env"](parent)
        self.assertEqual(parent, original)
        self.assertEqual(child["HF_HOME"], parent["HF_HOME"])
        for key in ("PYTORCH_CUDA_ALLOC_CONF", "PYTORCH_ALLOC_CONF"):
            self.assertEqual(child[key], "expandable_segments:True")
        self.assertEqual(child["HF_ENABLE_PARALLEL_LOADING"], "false")

    def test_skip_warmup_only_during_target_load(self):
        from types import SimpleNamespace
        from unittest.mock import Mock

        warmup = Mock()
        utils = SimpleNamespace(caching_allocator_warmup=warmup)

        def loader(name, **kw):
            utils.caching_allocator_warmup(None, {}, None)
            if name == "fail":
                raise MemoryError()
            return name, kw

        load = self.ns["load_router_target"]
        result = load(utils, loader, "target", device_map={"": 0}, quantization_config="nf4")
        self.assertEqual(result, ("target", {"device_map": {"": 0}, "quantization_config": "nf4"}))
        self.assertIs(utils.caching_allocator_warmup, warmup)
        with self.assertRaises(MemoryError):
            load(utils, loader, "fail")
        self.assertIs(utils.caching_allocator_warmup, warmup)
        warmup.assert_not_called()
