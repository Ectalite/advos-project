#!/usr/bin/env python3
"""
THP settings study harness.

Runs the project's own evaluation driver (scripts/evaluation/driver.py) over every
transparent-huge-page knob exposed by this kernel, with several passes per config:

  E1  enabled x defrag x use_zero_page full sweep (managed driver), all workloads
  E2  working-set scaling (regions) for disabled / always / selective
  E3  khugepaged knobs (scan_sleep, pages_to_scan, max_ptes_none, khugepaged/defrag)
  E4  mTHP folio sizes (hugepages-<N>kB/enabled), observe-mode driver

Knobs the driver does not manage (khugepaged/*, mTHP sizes, perf_event_paranoid)
are written here with sudo; their original values are journaled to
thp_study/host_original.json and restored in a finally block (and by --restore).

Progress is appended to thp_study/PROGRESS.md. Re-running skips finished configs.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

STUDY = Path(__file__).resolve().parent
ROOT = STUDY.parent
RESULTS = STUDY / "results"
PROGRESS = STUDY / "PROGRESS.md"
JOURNAL = STUDY / "host_original.json"
BIN = ROOT / "build/evaluation/release"
THP = Path("/sys/kernel/mm/transparent_hugepage")
KH = THP / "khugepaged"
PARANOID = Path("/proc/sys/kernel/perf_event_paranoid")
MTHP_SIZES = [16, 32, 64, 128, 256, 512, 1024, 2048]

CPU = "3"          # pin workloads to one core to cut scheduler noise
REGIONS = "256"    # 256 x 2 MiB = 512 MiB working set (well past the dTLB reach)
ITER = "10"        # steady-state passes inside each sample
REPS = 5           # independent passes (fresh process each) per configuration

# ---------------------------------------------------------------- host knobs
def managed_paths() -> list[Path]:
    return ([THP / "enabled", THP / "defrag", THP / "use_zero_page", PARANOID]
            + [KH / n for n in ("scan_sleep_millisecs", "pages_to_scan", "max_ptes_none",
                                 "defrag", "alloc_sleep_millisecs")]
            + [THP / f"hugepages-{s}kB/enabled" for s in MTHP_SIZES])


def read(path: Path) -> str:
    value = path.read_text().strip()
    return value.split("[", 1)[1].split("]", 1)[0] if "[" in value else value


def write(path: Path, value: str) -> None:
    if read(path) == str(value):
        return
    subprocess.run(["sudo", "-n", "tee", str(path)], input = f"{value}\n", text = True,
                   stdout = subprocess.DEVNULL, check = True)
    if read(path) != str(value):
        raise RuntimeError(f"kernel rejected {path}={value}")


def save_journal() -> None:
    if JOURNAL.exists():          # a previous crashed run: keep the true originals
        return
    JOURNAL.write_text(json.dumps({str(p): read(p) for p in managed_paths()}, indent = 2))


def restore() -> None:
    if not JOURNAL.exists():
        return
    original = json.loads(JOURNAL.read_text())
    for path, value in original.items():
        try:
            write(Path(path), value)
        except Exception as error:  # keep going, report at the end
            log(f"**RESTORE FAILED** `{path}` -> `{value}`: {error}")
            return
    JOURNAL.unlink()
    log("Host THP / khugepaged / perf settings restored to original values.")


def vmstat_thp() -> dict[str, int]:
    out = {}
    for line in Path("/proc/vmstat").read_text().splitlines():
        key, value = line.split()
        if key.startswith("thp_"):
            out[key] = int(value)
    return out

# ---------------------------------------------------------------- progress
def log(message: str) -> None:
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with PROGRESS.open("a") as stream:
        stream.write(f"- `{stamp}` {message}\n")
    print(f"[{stamp}] {message}", flush = True)

# ---------------------------------------------------------------- one config
def run_config(exp: str, name: str, knobs: dict[Path, str], driver_args: list[str],
               binaries: list[str]) -> None:
    out = RESULTS / exp / name
    done = out / "DONE.json"
    if done.exists():
        log(f"{exp}/{name}: already done, skipped")
        return
    out.mkdir(parents = True, exist_ok = True)
    for path, value in knobs.items():
        write(path, value)
    before = vmstat_thp()
    knob_text = ", ".join(f"{p.relative_to('/sys/kernel/mm') if str(p).startswith('/sys') else p}={v}"
                          for p, v in knobs.items()) or "driver-managed only"
    log(f"{exp}/{name}: START ({knob_text})")
    started = time.monotonic()
    command = [sys.executable, "-B", "-m", "scripts.evaluation.driver",
               *[f"--binary={b}={BIN / b}" for b in binaries],
               "--results", str(out), "--cpu", CPU, "--shrink_underused", "0", *driver_args]
    with (out / "driver.log").open("w") as stream:
        code = subprocess.run(command, cwd = ROOT, stdout = stream, stderr = subprocess.STDOUT).returncode
    delta = {k: v - before.get(k, 0) for k, v in vmstat_thp().items() if v - before.get(k, 0)}
    manifests = sorted(out.glob("*/manifest.json"))
    status = {}
    if manifests:
        manifest = json.loads(manifests[-1].read_text())
        for sample in manifest["samples"]:
            status[sample["status"]] = status.get(sample["status"], 0) + 1
    record = {"exp": exp, "name": name, "knobs": {str(p): v for p, v in knobs.items()},
              "driver_args": driver_args, "binaries": binaries, "returncode": code,
              "seconds": round(time.monotonic() - started, 1), "sample_status": status,
              "vmstat_thp_delta": delta}
    done.write_text(json.dumps(record, indent = 2))
    log(f"{exp}/{name}: END rc={code} in {record['seconds']}s, samples {status}, "
        f"vmstat {{{', '.join(f'{k}: {v}' for k, v in delta.items() if k in ('thp_fault_alloc', 'thp_fault_fallback', 'thp_collapse_alloc', 'thp_split_pmd'))}}}")

# ---------------------------------------------------------------- experiments
COMMON = ["--regions", REGIONS, "--iterations", ITER, "--repetitions", str(REPS)]
KH_DEFAULT = {KH / "scan_sleep_millisecs": "10000", KH / "pages_to_scan": "4096",
              KH / "max_ptes_none": "511", KH / "defrag": "1", KH / "alloc_sleep_millisecs": "60000"}


def e1() -> None:
    """Full enabled x defrag x use_zero_page sweep; every workload, every pattern."""
    for test in ("matrix", "chase", "hash"):
        run_config("E1_sweep", test, dict(KH_DEFAULT),
                   [*COMMON, "--use_zero_page", "1", "0"], [test])
    run_config("E1_sweep", "allocation", dict(KH_DEFAULT),
               [*COMMON, "--use_zero_page", "1", "0", "--allocator", "glibc"], ["allocation"])


def e2() -> None:
    """Working-set scaling: 32 MiB .. 2 GiB."""
    for regions in ("16", "64", "256", "1024"):
        run_config("E2_scaling", f"regions_{regions}", dict(KH_DEFAULT),
                   ["--regions", regions, "--iterations", ITER, "--repetitions", str(REPS),
                    "--policy", "disabled", "always", "selective", "--defrag_schemes", "always",
                    "--use_zero_page", "0", "--pattern", "dense", "random"],
                   ["matrix", "chase", "hash"])


def e3() -> None:
    """khugepaged tunables, with a 3 s observation window for background collapse."""
    fast = {**KH_DEFAULT, KH / "scan_sleep_millisecs": "100", KH / "pages_to_scan": "65536"}
    configs = {
        "default_sleep10000_scan4096": dict(KH_DEFAULT),
        "sleep1000_scan4096": {**KH_DEFAULT, KH / "scan_sleep_millisecs": "1000"},
        "sleep100_scan4096": {**KH_DEFAULT, KH / "scan_sleep_millisecs": "100"},
        "sleep100_scan65536": fast,
        "fast_maxptesnone256": {**fast, KH / "max_ptes_none": "256"},
        "fast_maxptesnone64": {**fast, KH / "max_ptes_none": "64"},
        "fast_maxptesnone0": {**fast, KH / "max_ptes_none": "0"},
        "fast_khdefrag0": {**fast, KH / "defrag": "0"},
    }
    for name, knobs in configs.items():
        run_config("E3_khugepaged", name, knobs,
                   ["--regions", REGIONS, "--iterations", ITER, "--repetitions", "3",
                    "--wait-ms", "3000", "--policy", "disabled", "khugepaged",
                    "--defrag_schemes", "always", "--use_zero_page", "0",
                    "--pattern", "dense", "sparse", "phase"], ["matrix", "chase"])


def e4() -> None:
    """mTHP folio sizes. Driver in observe mode; this harness owns enabled/mTHP knobs."""
    for size in [0, *MTHP_SIZES]:
        knobs = {**KH_DEFAULT, THP / "enabled": "madvise", THP / "defrag": "always",
                 THP / "use_zero_page": "0"}
        for s in MTHP_SIZES:
            knobs[THP / f"hugepages-{s}kB/enabled"] = "madvise" if s == size else "never"
        run_config("E4_mthp", f"size_{size or 4}kB", knobs,
                   ["--environment", "observe", "--regions", REGIONS, "--iterations", ITER,
                    "--repetitions", str(REPS), "--policy", "always", "--defrag_schemes", "always",
                    "--use_zero_page", "0", "--pattern", "dense", "sparse", "random"],
                   ["matrix", "chase", "hash"])


EXPERIMENTS = {"E1": e1, "E2": e2, "E3": e3, "E4": e4}


def main() -> int:
    parser = argparse.ArgumentParser(description = __doc__, formatter_class = argparse.RawDescriptionHelpFormatter)
    parser.add_argument("experiments", nargs = "*", default = list(EXPERIMENTS))
    parser.add_argument("--restore", action = "store_true", help = "only restore journaled host settings")
    args = parser.parse_args()
    if args.restore:
        restore()
        return 0
    if not PROGRESS.exists():
        PROGRESS.write_text("# THP study — progress log\n\n")
    save_journal()
    log(f"Study run started: experiments {args.experiments}; originals journaled to `{JOURNAL.name}`")
    try:
        # Allow user-space-only dTLB counters for our own processes (kernel default is 2).
        write(PARANOID, "2")
        for exp in args.experiments:
            EXPERIMENTS[exp]()
    except BaseException as error:
        log(f"**ABORTED**: {error!r}")
        raise
    finally:
        restore()
    log("Study run finished.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
