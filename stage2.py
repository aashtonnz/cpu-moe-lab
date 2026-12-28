"""Reproducible llama.cpp CPU benchmark. Python 3.10+ standard library."""
import argparse
import csv
import hashlib
import json
import math
import os
import platform
import shutil
import statistics
import subprocess
import time
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build-stage2"
DOMAINS = ("code", "reasoning", "prose")
WIDTHS = (0, 2, 4)
MODELS = (
    ("bartowski/Qwen_Qwen3-30B-A3B-Instruct-2507-GGUF",
     "6c6e8692f43e4ca663f7ece8229a1361090d3a4c",
     "Qwen_Qwen3-30B-A3B-Instruct-2507-IQ3_XS.gguf", 12736460800,
     "00941f5286d5ce3cbfe809c65a42ce8f090ca7c9644dcaad812901aefe56816f"),
    ("Qwen/Qwen3-0.6B-GGUF", "23749fefcc72300e3a2ad315e1317431b06b590a",
     "Qwen3-0.6B-Q8_0.gguf", 639446688,
     "9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031"),
)


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(4 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def prepare(folder, spec, download):
    repo, rev, name, size, sha = spec
    path = folder / name
    if not path.exists():
        if not download:
            raise FileNotFoundError(f"Missing {path}. Use --download or provide the pinned files.")
        folder.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".gguf.part")
        offset = part.stat().st_size if part.exists() else 0
        if shutil.disk_usage(folder).free < size - offset:
            raise OSError(f"Need {size-offset:,} more free bytes for {name}")
        url = f"https://huggingface.co/{repo}/resolve/{rev}/{name}"
        # Keep partial files across interruptions. Never append a full response
        # to an existing fragment when the server ignores a byte range.
        while offset < size:
            end = min(size, offset + (64 << 20)) - 1
            print(f"Downloading {name} {100 * offset / size:.1f}%", flush=True)
            request = urllib.request.Request(url, headers={"Range": f"bytes={offset}-{end}"})
            with urllib.request.urlopen(request, timeout=120) as response:
                if response.status == 206:
                    if response.headers.get("Content-Range") != f"bytes {offset}-{end}/{size}":
                        raise OSError("Invalid Content-Range")
                elif response.status == 200 and offset == 0:
                    end = size - 1
                else:
                    raise OSError(f"Cannot resume {name} at {offset}")
                with part.open("ab") as out:
                    shutil.copyfileobj(response, out, 4 << 20)
            offset = part.stat().st_size
            if offset != end + 1:
                raise OSError(f"Incomplete response. Rerun with --download to resume {name}.")
    else:
        part = path
    print(f"Checking {name}", flush=True)
    if part.stat().st_size != size or digest(part) != sha:
        raise ValueError(f"Wrong size or SHA-256 for {part}. Check the file before retrying.")
    if part != path:
        part.rename(path)
    return path


def build(target="cpu-moe"):
    subprocess.run(["cmake", "-S", ROOT / "bench", "-B", BUILD,
                    "-DCMAKE_BUILD_TYPE=Release"], check=True)
    subprocess.run(["cmake", "--build", BUILD, "--config", "Release",
                    "--target", target, "--parallel", "4"], check=True)
    return BUILD / "out" / (target + (".exe" if os.name == "nt" else ""))


def read_probe(exe, threads):
    probe = exe.with_name("cpu-read" + exe.suffix)
    output = subprocess.check_output([probe, str(threads)], text=True)
    rates = [float(x) for x in output.splitlines()]
    if len(rates) != 7 or not all(math.isfinite(x) and x > 0 for x in rates):
        raise ValueError("Invalid sequential read samples")
    return {"buffer_mib": 512, "gb_s": rates, "median_gb_s": statistics.median(rates)}


def analyse(rows, tokens, repeats):
    """Compare matched trials. A truncated or duplicated run must never pass."""
    expected = {(r, d, k) for r in range(1, repeats+1) for d in DOMAINS for k in WIDTHS}
    trials = {}
    for row in rows:
        key = (int(row["repeat"]), row["domain"], int(row["k"]))
        if key not in expected or key in trials:
            raise ValueError(f"Unexpected or duplicate trial {key}")
        v = {name: float(row[name]) for name in ("prefill_ms", "decode_ms", "draft_ms", "verify_ms")}
        for name in ("passes", "proposed", "accepted", "prompt_tokens", "peak_kib"):
            v[name] = int(row[name])
        ids = tuple(map(int, row["token_ids"].split()))
        n = tokens - 1  # first token came from prefill
        if not (all(math.isfinite(x) for x in v.values()) and len(ids) == tokens and v["passes"] + v["accepted"] == n
                and 0 <= v["accepted"] <= v["proposed"] <= key[2]*v["passes"]
                and (key[2] == 0) == (v["proposed"] == 0)
                and 0 < v["verify_ms"] <= v["decode_ms"] and v["prefill_ms"] > 0
                and 0 <= v["draft_ms"] <= v["decode_ms"]):
            raise ValueError(f"Inconsistent counts or timing for {key}")
        v["ids"] = ids
        v["decode_tps"] = n / (v["decode_ms"]/1000)
        v["request_tps"] = tokens * 1000 / (v["prefill_ms"] + v["decode_ms"])
        trials[key] = v
    if trials.keys() != expected:
        raise ValueError("Incomplete benchmark")
    results = {}
    for k in WIDTHS:
        subset = []
        for (r, d, width), v in trials.items():
            if width != k:
                continue
            base = trials[r, d, 0]
            if v["prompt_tokens"] != base["prompt_tokens"]:
                raise ValueError("Prompt lengths differ")
            v["matches"] = v["ids"] == base["ids"]
            v["decode_ratio"] = v["decode_tps"] / base["decode_tps"]
            v["request_ratio"] = v["request_tps"] / base["request_tps"]
            subset.append(v)
        def total(field):
            return sum(v[field] for v in subset)
        def median(field):
            return statistics.median(v[field] for v in subset)
        results[k] = {
            "trials": len(subset), "matching_outputs": total("matches"),
            "decode_tps_median": median("decode_tps"),
            "decode_tps_range": [fn(v["decode_tps"] for v in subset) for fn in (min, max)],
            "request_tps_median": median("request_tps"),
            "paired_decode_ratio_median": median("decode_ratio"),
            "faster_decode_trials": sum(v["decode_ratio"] > 1 for v in subset),
            "decode_ratio_by_domain": {
                d: statistics.median(trials[r, d, k]["decode_ratio"] for r in range(1, repeats+1))
                for d in DOMAINS
            },
            "paired_request_ratio_median": median("request_ratio"),
            "prefill_ms_median": median("prefill_ms"),
            "draft_ms_per_pass": total("draft_ms") / total("passes"),
            "target_ms_per_pass": total("verify_ms") / total("passes"),
            "output_per_pass": len(subset)*(tokens-1) / total("passes"),
            "acceptance": total("accepted") / total("proposed") if k else None,
            "peak_process_kib": max(v["peak_kib"] for v in subset),
        }
    return results


def host_info():
    info = dict(system=platform.system(), release=platform.release(),
                arch=platform.machine(), cpu=platform.processor(), logical_cpus=os.cpu_count())
    if platform.system() == "Linux":
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                info["cpu"] = line.split(":", 1)[1].strip()
                break
        for name in ("cpu.max", "memory.max"):
            p = Path("/sys/fs/cgroup") / name
            if p.is_file():
                info[name] = p.read_text().strip()
    elif platform.system() == "Darwin":
        info["cpu"] = subprocess.getoutput("sysctl -n machdep.cpu.brand_string")
    return info


def save_results(dest, tokens, repeats):
    """Recalculate from the persisted rows and package only the intended artifacts."""
    with (dest / "trials.csv").open(newline="") as f:
        results = analyse(csv.DictReader(f), tokens, repeats)
    (dest / "summary.json").write_text(json.dumps(results, indent=2))
    lines = [
        "# CPU MoE benchmark", "",
        f"Each mode ran {repeats} times on each of three prompts, with {tokens} output tokens per trial.",
        "Rates are medians. Paired ratios compare each trial with ordinary decoding for the same prompt and repeat.",
        "A ratio above 1.00 means faster generation. Request rates include prompt processing.", "",
        "| Draft length | Decode tokens/s | Request tokens/s | Paired decode ratio | Paired request ratio | Exact matches |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for k, r in results.items():
        lines.append(f"| {k or 'Ordinary'} | {r['decode_tps_median']:.2f} | {r['request_tps_median']:.2f} "
                     f"| {r['paired_decode_ratio_median']:.3f} | {r['paired_request_ratio_median']:.3f} "
                     f"| {r['matching_outputs']}/{r['trials']} |")
    if any(r["matching_outputs"] < r["trials"] for r in results.values()):
        lines.extend(["", "**Greedy outputs diverged.** Inspect the token IDs before drawing speed conclusions."])
    lines.extend(["", "## Time per output token", "",
                  "Component times pool all timed output tokens after the initial prompt. Verification includes token selection and rollback. Minor loop overhead is excluded.", "",
                  "| Draft length | Draft ms/token | Target ms/token | Output tokens/pass | Accepted proposals |",
                  "|---|---:|---:|---:|---:|"])
    for k, r in results.items():
        y = r["output_per_pass"]
        accepted = f"{r['acceptance']:.1%}" if k else "n/a"
        lines.append(f"| {k or 'Ordinary'} | {r['draft_ms_per_pass']/y:.2f} | "
                     f"{r['target_ms_per_pass']/y:.2f} | {y:.3f} | {accepted} |")
    info = json.loads((dest / "run.json").read_text())
    if "sequential_read" in info:
        bandwidth = info["sequential_read"]["median_gb_s"]
        lines.extend(["", f"The separate 512 MiB sequential read probe reached a median of {bandwidth:.2f} GB/s. "
                      "This gives context for the host and does not measure model traffic."])
    lines.extend(["", "See run.json for the machine and model settings, trials.csv for individual timings and summary.json for ranges and prompt-level ratios.", ""])
    (dest / "report.md").write_text("\n".join(lines), encoding="utf-8")
    with zipfile.ZipFile(dest / "stage2_results.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for name in ("report.md", "summary.json", "run.json", "trials.csv"):
            archive.write(dest / name, name)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true", help="download missing pinned models (~12.46 GiB)")
    parser.add_argument("--models", default=ROOT / "models", type=Path)
    parser.add_argument("--threads", default=4, type=int)
    parser.add_argument("--tokens", default=64, type=int)
    parser.add_argument("--repeats", default=3, type=int)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not (1 <= args.threads <= 256 and 8 <= args.tokens <= 1792 and args.repeats >= 1):
        parser.error("Use 1–256 threads, 8–1792 tokens and at least one repeat.")
    if args.output and args.output.exists():
        parser.error("Choose a new output directory.")
    if not shutil.which("cmake"):
        parser.error("Install CMake 3.20 or newer and a C++17 toolchain before running.")
    models = [prepare(args.models, spec, args.download) for spec in MODELS]
    exe = build()
    dest = args.output or ROOT / "stage2-runs" / time.strftime("%Y%m%d-%H%M%S")
    dest.mkdir(parents=True, exist_ok=False)
    run = dict(host=host_info(), threads=args.threads, tokens=args.tokens, repeats=args.repeats,
               models=MODELS, llama_cpp="b8180", context=2048, sampling="greedy, EOG suppressed",
               executable_sha256=digest(exe), source_sha256=digest(ROOT / "bench/main.cpp"),
               header_sha256=digest(ROOT / "bench/model.hpp"))
    (dest / "run.json").write_text(json.dumps(run, indent=2))
    print(f"Writing {dest}", flush=True)
    with (dest / "trials.csv").open("w", newline="") as out:
        subprocess.run([exe, *models, str(args.threads), str(args.tokens), str(args.repeats)],
                       stdout=out, env=dict(os.environ, OMP_NUM_THREADS=str(args.threads)), check=True)
    run["sequential_read"] = read_probe(exe, args.threads)
    (dest / "run.json").write_text(json.dumps(run, indent=2))
    results = save_results(dest, args.tokens, args.repeats)
    print(f"Results saved to {dest / 'stage2_results.zip'}")
    print("k   decode t/s   request t/s   paired decode   paired request   matches")
    for k, r in results.items():
        print(f"{k}   {r['decode_tps_median']:10.2f}   {r['request_tps_median']:11.2f}"
              f"   {r['paired_decode_ratio_median']:12.3f}x   {r['paired_request_ratio_median']:13.3f}x"
              f"   {r['matching_outputs']}/{r['trials']}")
    if any(r["matching_outputs"] < r["trials"] for r in results.values()):
        print("WARNING: Greedy outputs diverged. Inspect token IDs before comparing speeds.")


if __name__ == "__main__":
    main()
