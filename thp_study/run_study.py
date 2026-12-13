#!/usr/bin/env python3
"""
THP settings study harness.

Runs the project's own evaluation driver (scripts/evaluation/driver.py) over every
transparent-huge-page knob exposed by this kernel, with several passes per config:

  E1  enabled x defrag x use_zero_page full sweep (managed driver), all workloads
  E2  working-set scaling (regions) for disabled / always / selective
  E3  khugepaged knobs (scan_sleep, pages_to_scan, max_ptes_none, khugepaged/defrag)
  E4  mTHP folio sizes (hugepages-<N>kB/enabled), observe-mode driver
  E12 khugepaged collapse to mTHP sizes (Linux 7.2+), E3-style

Knobs the driver does not manage (khugepaged/*, mTHP sizes, perf_event_paranoid)
are written here with sudo; their original values are journaled to
thp_study/host_original.json and restored in a finally block (and by --restore).

Progress is appended to thp_study/PROGRESS.md. Re-running skips finished configs.
"""
from __future__ import annotations

import argparse
import json
import os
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
SWAPFILE = Path("/var/tmp/thp-study.swap")   # temporary swap for MADV_PAGEOUT (E7); removed by restore()
CONFIG_LOCAL = ROOT / "config.local.json"
# STUDY_KERNEL_TAG=k617 re-runs experiments into results/<exp>_k617/ (e.g. on the 6.17 bpf_fault kernel),
# leaving the original results alone; analyze.py selects by exact exp name, so it ignores them.
# thp_study/compare_kernels.py compares the two.
KERNEL_TAG = os.environ.get("STUDY_KERNEL_TAG", "")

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
    swap_off()
    backup = original.pop("config_local_backup", None)
    if backup is not None:
        CONFIG_LOCAL.write_text(backup)
    for path, value in original.items():
        try:
            write(Path(path), value)
        except Exception as error:  # keep going, report at the end
            log(f"**RESTORE FAILED** `{path}` -> `{value}`: {error}")
            return
    JOURNAL.unlink()
    log("Host THP / khugepaged / perf settings restored to original values.")


def swap_on(size_gib: int = 4) -> None:
    """Temporary swap file so MADV_PAGEOUT can free anonymous memory (zram is not built for this kernel)."""
    if str(SWAPFILE) in Path("/proc/swaps").read_text():
        return
    for command in (["fallocate", "-l", f"{size_gib}G", str(SWAPFILE)], ["chmod", "600", str(SWAPFILE)],
                    ["mkswap", str(SWAPFILE)], ["swapon", "--priority", "100", str(SWAPFILE)]):
        subprocess.run(["sudo", "-n", *command], check = True, stdout = subprocess.DEVNULL)
    log(f"Temporary swap enabled: `{SWAPFILE}` ({size_gib} GiB)")


def swap_off() -> None:
    if str(SWAPFILE) in Path("/proc/swaps").read_text():
        subprocess.run(["sudo", "-n", "swapoff", str(SWAPFILE)], check = True)
    if SWAPFILE.exists():
        subprocess.run(["sudo", "-n", "rm", "-f", str(SWAPFILE)], check = True)
        log(f"Temporary swap removed: `{SWAPFILE}`")


# E1-E12 were measured with the handler's old 384/256 thresholds; the project default became 256/64
# after the E13 sweep (finding 17). Pinned here so re-runs reproduce the report.
LEGACY_THRESHOLDS = {"density_threshold_pages": 384, "run_threshold_pages": 256}


def set_reclaim_config(thresholds: dict | None = None, **values: int) -> None:
    """Edit reclaim_* keys in config.local.json (and pin LEGACY_THRESHOLDS); the original text is journaled for restore()."""
    journal = json.loads(JOURNAL.read_text())
    if "config_local_backup" not in journal:
        journal["config_local_backup"] = CONFIG_LOCAL.read_text()
        JOURNAL.write_text(json.dumps(journal, indent = 2))
    config = json.loads(journal["config_local_backup"])
    config["policy"].update(LEGACY_THRESHOLDS if thresholds is None else thresholds)
    config["policy"].update({f"reclaim_{k}": v for k, v in values.items()})
    CONFIG_LOCAL.write_text(json.dumps(config, indent = 2) + "\n")


def vmstat_thp() -> dict[str, int]:
    out = {}
    for line in Path("/proc/vmstat").read_text().splitlines():
        key, value = line.split()
        if key.startswith("thp_"):
            out[key] = int(value)
    # Per-size mTHP counters (kernel >= 6.9): khugepaged collapses to sizes below 2 MiB only show up here
    # (AnonHugePages counts PMD-sized pages only). Recorded as mthp_<size>kB_<counter>.
    for size in MTHP_SIZES:
        for name in ("collapse_alloc", "collapse_alloc_failed", "collapse_exceed_none_pte", "anon_fault_alloc", "split"):
            path = THP / f"hugepages-{size}kB/stats/{name}"
            if path.exists():
                out[f"mthp_{size}kB_{name}"] = int(path.read_text())
    return out

# ---------------------------------------------------------------- progress
def log(message: str) -> None:
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with PROGRESS.open("a") as stream:
        stream.write(f"- `{stamp}` {message}\n")
    print(f"[{stamp}] {message}", flush = True)

# ---------------------------------------------------------------- one config
def run_config(exp: str, name: str, knobs: dict[Path, str], driver_args: list[str],
               binaries: list[str], reclaim: dict | None = None, thresholds: dict | None = None) -> None:
    if KERNEL_TAG:
        exp = f"{exp}_{KERNEL_TAG}"
    out = RESULTS / exp / name
    done = out / "DONE.json"
    if done.exists():
        log(f"{exp}/{name}: already done, skipped")
        return
    out.mkdir(parents = True, exist_ok = True)
    for path, value in knobs.items():
        write(path, value)
    if reclaim is not None or thresholds is not None:
        set_reclaim_config(thresholds, **(reclaim or {}))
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
    record = {"exp": exp, "name": name, "knobs": {str(p): v for p, v in knobs.items()}, "reclaim": reclaim,
              "thresholds": thresholds,
              "driver_args": driver_args, "binaries": binaries, "returncode": code,
              "seconds": round(time.monotonic() - started, 1), "sample_status": status,
              "kernel": os.uname().release,
              "vmstat_thp_delta": delta}
    done.write_text(json.dumps(record, indent = 2))
    log(f"{exp}/{name}: END rc={code} in {record['seconds']}s, samples {status}, "
        f"vmstat {{{', '.join(f'{k}: {v}' for k, v in delta.items() if k in ('thp_fault_alloc', 'thp_fault_fallback', 'thp_collapse_alloc', 'thp_split_pmd') or k.endswith('kB_collapse_alloc'))}}}")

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


def e12() -> None:
    """khugepaged collapse to mTHP sizes (Linux 7.2+): populate with 4 KiB pages, MADV_HUGEPAGE, 3 s window.
    Same driver setup as E3's fast config; only the enabled sizes and max_ptes_none change.
    Coverage below 2 MiB is in the mthp_<size>kB_* vmstat deltas, not in anon_huge_kib.
    Observe-mode driver (as E4): the managed driver resets every mTHP size to never / 2048kB to inherit
    before each sample, so this harness owns enabled, defrag, use_zero_page and the sizes."""
    fast = {**KH_DEFAULT, KH / "scan_sleep_millisecs": "100", KH / "pages_to_scan": "65536",
            THP / "enabled": "madvise", THP / "defrag": "always", THP / "use_zero_page": "0"}

    def sizes(*enabled, pmd = False):
        knobs = {THP / f"hugepages-{s}kB/enabled": ("madvise" if s in enabled else "never") for s in MTHP_SIZES[:-1]}
        knobs[THP / "hugepages-2048kB/enabled"] = "inherit" if pmd else "never"
        return knobs
    configs = {
        "pmd_only_mpn511": {**fast, **sizes(pmd = True)},
        "m16_mpn511": {**fast, **sizes(16)},
        "m64_mpn511": {**fast, **sizes(64)},
        "m256_mpn511": {**fast, **sizes(256)},
        "m1024_mpn511": {**fast, **sizes(1024)},
        "m64_mpn0": {**fast, **sizes(64), KH / "max_ptes_none": "0"},
        "m64_pmd_mpn511": {**fast, **sizes(64, pmd = True)},
    }
    for name, knobs in configs.items():
        run_config("E12_mthp_khugepaged", name, knobs,
                   ["--environment", "observe", "--regions", REGIONS, "--iterations", ITER, "--repetitions", "3",
                    "--wait-ms", "3000", "--policy", "disabled", "khugepaged",
                    "--defrag_schemes", "always", "--use_zero_page", "0",
                    "--pattern", "dense", "sparse", "partial", "phase"], ["matrix", "chase"])


RECLAIM_DEFAULT = {"interval_ms": 100, "cold_epochs": 3, "zero_threshold_pages": 256}


def timeline(name: str, test: str, policy: str, pattern: str, wait_ms: int, steady_ms: int) -> None:
    """Run one binary directly and poll its RSS / AnonHugePages / VmSwap every 20 ms."""
    out = RESULTS / "E7_reclaim" / "timeline"
    out.mkdir(parents = True, exist_ok = True)
    target = out / f"{name}.csv"
    if target.exists():
        return
    result = out / f"{name}.json"
    result.unlink(missing_ok = True)
    command = ["taskset", "-c", CPU, str(BIN / test), "--results", str(result), "--policy", policy,
               "--pattern", pattern, "--regions", REGIONS, "--iterations", "1", "--threads", "1",
               "--wait-ms", str(wait_ms), "--seed", "477", "--min-steady-ms", str(steady_ms)]
    child = subprocess.Popen(command, cwd = ROOT, stdout = subprocess.DEVNULL, stderr = subprocess.DEVNULL)
    rows = ["t_ms,rss_kib,anon_huge_kib,swap_kib"]
    start = time.monotonic()
    while child.poll() is None:
        values = {"Rss": 0, "AnonHugePages": 0, "Swap": 0}
        try:
            for line in Path(f"/proc/{child.pid}/smaps_rollup").read_text().splitlines():
                key = line.split(":")[0]
                if key in values:
                    values[key] = int(line.split()[1])
        except (OSError, ValueError, IndexError):
            pass
        rows.append(f"{(time.monotonic() - start) * 1000:.0f},{values['Rss']},{values['AnonHugePages']},{values['Swap']}")
        time.sleep(0.02)
    target.write_text("\n".join(rows) + "\n")
    log(f"E7_reclaim/timeline/{name}: rc={child.returncode}, {len(rows) - 1} points")


def e7() -> None:
    """selective_reclaim vs baselines, with temporary swap so MADV_PAGEOUT really frees memory."""
    swap_on()
    common = ["--regions", REGIONS, "--iterations", "1", "--repetitions", str(REPS), "--min-steady-ms", "2000",
              "--defrag_schemes", "always", "--use_zero_page", "0"]
    # Main comparison: steady workload, no idle gap.
    run_config("E7_reclaim", "main", dict(KH_DEFAULT),
               [*common, "--policy", "disabled", "always", "selective", "selective_reclaim",
                "--pattern", "dense", "random", "phase", "partial", "sparse"],
               ["matrix", "chase", "hash"], reclaim = RECLAIM_DEFAULT)
    # Idle gap after population: everything goes cold, then the hot set must come back.
    run_config("E7_reclaim", "idle_gap", dict(KH_DEFAULT),
               [*common, "--wait-ms", "1500", "--policy", "selective", "selective_reclaim",
                "--pattern", "dense", "phase"], ["chase", "matrix"], reclaim = RECLAIM_DEFAULT)
    # Sensitivity to the cold threshold.
    for cold in (1, 3, 10):
        run_config("E7_reclaim", f"cold_epochs_{cold}", dict(KH_DEFAULT),
                   [*common, "--policy", "selective_reclaim", "--pattern", "dense", "phase"], ["chase"],
                   reclaim = {**RECLAIM_DEFAULT, "cold_epochs": cold})
    set_reclaim_config(**RECLAIM_DEFAULT)
    # Memory timelines (host enabled=madvise is enough for both selective policies).
    write(THP / "enabled", "madvise")
    for policy in ("selective", "selective_reclaim"):
        for pattern, wait in (("phase", 0), ("partial", 0), ("dense", 1500)):
            timeline(f"chase_{pattern}_wait{wait}_{policy}", "chase", policy, pattern, wait, 3000)


NEW_THRESHOLDS = {"density_threshold_pages": 256, "run_threshold_pages": 64}


def e13c() -> None:
    """selective_reclaim after the shrink-rule fix (shrink only regions that no longer qualify for
    promotion), at the old (384/256) and new (256/64) thresholds. Same setup as E7 "main", which ran
    the old rule at 384/256."""
    swap_on()
    common = ["--regions", REGIONS, "--iterations", "1", "--repetitions", str(REPS), "--min-steady-ms", "2000",
              "--defrag_schemes", "always", "--use_zero_page", "0"]
    try:
        for name, thresholds in (("reclaim_new_rule_t384_256", LEGACY_THRESHOLDS),
                                 ("reclaim_new_rule_t256_64", NEW_THRESHOLDS)):
            run_config("E13c_reclaim", name, dict(KH_DEFAULT),
                       [*common, "--policy", "disabled", "always", "selective", "selective_reclaim",
                        "--pattern", "dense", "random", "phase", "partial", "sparse"],
                       ["matrix", "chase", "hash"], reclaim = RECLAIM_DEFAULT, thresholds = thresholds)
    finally:
        set_reclaim_config()   # back to the pinned legacy thresholds


def e14() -> None:
    """E1's synthetic setup (512 MiB, defrag=always, use_zero_page=0) at the new 256/64 thresholds,
    with selective at the old 384/256 on the same boot for a like-for-like comparison."""
    common = [*COMMON, "--defrag_schemes", "always", "--use_zero_page", "0",
              "--pattern", "dense", "sparse", "random", "phase"]
    tests = ("matrix", "chase", "hash")
    try:
        run_config("E14_newpol", "t256_64", dict(KH_DEFAULT),
                   [*common, "--test", *tests, "--policy", "disabled", "always", "selective"],
                   list(tests), thresholds = NEW_THRESHOLDS)
        run_config("E14_newpol", "t384_256", dict(KH_DEFAULT),
                   [*common, "--test", *tests, "--policy", "selective"],
                   list(tests), thresholds = LEGACY_THRESHOLDS)
    finally:
        set_reclaim_config()   # back to the pinned legacy thresholds


TCMALLOC_LIB = Path.home() / "benchmarks/tcmalloc/libtcmalloc.so"   # Google TCMalloc, shared (see run_external.py)


def e10() -> None:
    """Allocators: glibc malloc vs Google TCMalloc on the allocation workload, identical THP settings."""
    if not TCMALLOC_LIB.exists():
        raise RuntimeError(f"{TCMALLOC_LIB} missing")
    for regions in ("256", "1024"):            # 512 MiB / 2 GiB live-object budget
        run_config("E10_alloc", f"regions_{regions}", dict(KH_DEFAULT),
                   ["--regions", regions, "--iterations", ITER, "--repetitions", str(REPS),
                    "--policy", "disabled", "always", "--defrag_schemes", "always", "--use_zero_page", "0",
                    "--allocator", "glibc", "tcmalloc", "--tcmalloc", str(TCMALLOC_LIB)], ["allocation"])


def e11() -> None:
    """Threads: pop_bench (1 GiB, dense / random / sparse first touch from 1-8 threads) under 4 KiB pages,
    kernel THP=always, the userfaultfd handler (selective) and, on the bpf_fault kernel, its bpf port.
    Reports population cost per page, steady random-read cost, huge-page coverage and settle_ms (how long
    asynchronous promotions keep running after population = collapse latency)."""
    out = RESULTS / f"E11_threads{'_' + KERNEL_TAG if KERNEL_TAG else ''}"
    out.mkdir(parents = True, exist_ok = True)
    csv_path = out / "pop_bench.csv"
    pop = ROOT / "build/interpose/bpf/pop_bench"
    libs = {"selective": ROOT / "build/interpose/libthp_interpose.so",
            "bpf": ROOT / "build/interpose/libthp_interpose_bpf.so"}
    modes = ["none", "always", "selective"] + (["bpf"] if "bpf-fault" in os.uname().release else [])
    uffd = Path("/proc/sys/vm/unprivileged_userfaultfd")
    uffd_before = read(uffd)
    write(uffd, "1")
    rows = ["mode,pattern,threads,rep,populate_ns_per_page,steady_ns_per_op,anon_huge_MiB,huge_at_pop_MiB,settle_ms,rc"]
    try:
        for rep in range(3):
            for mode in modes:
                write(THP / "enabled", "always" if mode == "always" else "madvise")
                write(THP / "defrag", "madvise")
                for pattern in ("dense", "random", "sparse"):
                    for threads in (1, 2, 4, 8):
                        env = {k: v for k, v in os.environ.items() if k not in ("LD_PRELOAD", "THP_INTERPOSE_POLICY")}
                        if mode in libs:
                            env.update(LD_PRELOAD = str(libs[mode]), THP_INTERPOSE_POLICY = mode)
                        child = subprocess.run(["taskset", "-c", f"4-{3 + threads}", str(pop), "1024", pattern,
                                                str(threads), "1000", "10000"], env = env, capture_output = True,
                                               text = True, timeout = 600)
                        f = dict(kv.split("=", 1) for kv in child.stdout.split() if "=" in kv)
                        rows.append(",".join([mode, pattern, str(threads), str(rep)] +
                                             [f.get(k, "") for k in ("populate_ns_per_page", "steady_ns_per_op",
                                                                     "anon_huge_MiB", "huge_at_pop_MiB", "settle_ms")] +
                                             [str(child.returncode)]))
                        csv_path.write_text("\n".join(rows) + "\n")
            log(f"E11_threads: rep {rep + 1}/3 done ({len(rows) - 1} rows) -> {csv_path.relative_to(ROOT)}")
    finally:
        write(uffd, uffd_before)


EXPERIMENTS = {"E1": e1, "E2": e2, "E3": e3, "E4": e4, "E7": e7, "E10": e10, "E11": e11, "E12": e12, "E13c": e13c, "E14": e14}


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
    set_reclaim_config()   # pins LEGACY_THRESHOLDS; restore() puts config.local.json back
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
