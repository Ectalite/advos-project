#!/usr/bin/env python3
"""
E5 - THP `defrag` under fragmented physical memory.

E1 swept `defrag` on a clean machine, where free 2 MiB blocks are plentiful, so
the knob barely mattered. Here every sample runs twice:

  clean       drop caches + compact_memory, then run
  fragmented  drop caches + compact_memory, then `fragmenter` fills nearly all
              free RAM with 4 KiB pages and frees every other one: ~half of RAM
              is free, but only as order-0 holes. A THP fault can only get a
              2 MiB page by compacting (migrating the fragmenter's movable pages).

Each (condition, test, policy, pattern, defrag, repetition) is its own driver
invocation (--repetitions 1) on freshly fragmented memory: within one driver run,
the huge pages freed by an earlier sample would otherwise leave free 2 MiB
blocks for the next one. The schedule is shuffled (fixed seed).

Policies: disabled (baseline, defrag-insensitive, run once per defrag=always),
always (fault-time THP + MADV_HUGEPAGE: `defrag` decides direct compaction vs
fallback) and selective (MADV_COLLAPSE, which always compacts directly).

Results: thp_study/results/E5_fragmentation/<cond>__<test>__<policy>__<pattern>__<defrag>__r<rep>/
(picked up by analyze.py like the other experiments). Re-running skips finished samples.
"""
from __future__ import annotations

import json
import random
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_study as rs  # noqa: E402  (shared knob journal / restore / logging helpers)

EXP = "E5_fragmentation"
OUT = rs.RESULTS / EXP
FRAGMENTER = rs.STUDY / "fragmenter"
REGIONS = "1024"            # 2 GiB working set: large next to the 256 MiB fragmenter reserve
RESERVE_MIB = "256"         # free memory the fragmenter leaves untouched (OOM safety margin)
REPS = 5
TESTS = ["matrix", "chase"]
PATTERNS = ["dense", "random"]
DEFRAGS = ["always", "defer", "defer+madvise", "madvise", "never"]
OTHER_CPUS = "0-2,4-15"     # keep the fragmenter off the benchmark CPU
VMSTAT_KEYS = ("thp_", "compact_", "pgmigrate_")
# kcompactd's proactive compaction silently rebuilds free 2 MiB blocks out of the
# fragmenter's holes within seconds, so it is off for all of E5 (both conditions):
# huge pages then only come from the compaction the `defrag` knob asks for.
PROACTIVE = Path("/proc/sys/vm/compaction_proactiveness")
_managed = rs.managed_paths
rs.managed_paths = lambda: [*_managed(), PROACTIVE]   # journaled + restored with the rest


def vmstat() -> dict[str, int]:
    out = {}
    for line in Path("/proc/vmstat").read_text().splitlines():
        key, value = line.split()
        if key.startswith(VMSTAT_KEYS):
            out[key] = int(value)
    return out


def buddy() -> dict:
    """Free blocks per order summed over zones, plus free MiB in >= 2 MiB blocks."""
    orders = [0] * 11
    for line in Path("/proc/buddyinfo").read_text().splitlines():
        counts = [int(x) for x in line.split()[4:]]
        for i, c in enumerate(counts):
            orders[i] += c
    free_mib = sum(c * (4 << i) for i, c in enumerate(orders)) / 1024
    huge_mib = sum(c * (4 << i) for i, c in enumerate(orders) if i >= 9) / 1024
    return {"orders": orders, "free_mib": round(free_mib), "free_in_2m_blocks_mib": round(huge_mib)}


def clean_memory() -> None:
    subprocess.run(["sync"], check = True)
    for path, value in (("/proc/sys/vm/drop_caches", "3"), ("/proc/sys/vm/compact_memory", "1")):
        subprocess.run(["sudo", "-n", "tee", path], input = f"{value}\n", text = True,
                       stdout = subprocess.DEVNULL, check = True)


def start_fragmenter() -> tuple[subprocess.Popen, dict]:
    # Phase 2 of the fragmenter grabs leftover free 2 MiB blocks with MADV_HUGEPAGE;
    # defrag=never makes those faults take free blocks only, never compact.
    # (The driver sets enabled/defrag for the sample itself right after.)
    rs.write(rs.THP / "enabled", "madvise")
    rs.write(rs.THP / "defrag", "never")
    proc = subprocess.Popen(["taskset", "-c", OTHER_CPUS, str(FRAGMENTER), RESERVE_MIB],
                            stdout = subprocess.PIPE, text = True)
    line = proc.stdout.readline().split()          # blocks until fragmented (or the process died)
    if not line or line[0] != "ready":
        proc.kill()
        raise RuntimeError(f"fragmenter failed (rc={proc.wait()})")
    return proc, {"held_kib": int(line[1]), "freed_kib": int(line[2]),
                  "thp_grabbed_kib": int(line[3]), "free_in_2m_blocks_kib_after": int(line[4])}


def schedule() -> list[dict]:
    items = []
    for rep in range(REPS):
        for cond in ("clean", "fragmented"):
            for test in TESTS:
                for pattern in PATTERNS:
                    items.append(dict(cond = cond, test = test, policy = "disabled", pattern = pattern,
                                      defrag = "always", rep = rep))
                    for policy in ("always", "selective"):
                        for defrag in DEFRAGS:
                            items.append(dict(cond = cond, test = test, policy = policy,
                                              pattern = pattern, defrag = defrag, rep = rep))
    random.Random(477).shuffle(items)
    # Keep repetitions in order (all of rep 0 before rep 1, ...) so a partial run is still balanced.
    return sorted(items, key = lambda i: i["rep"])


def run_one(item: dict) -> str:
    name = "__".join([item["cond"], item["test"], item["policy"], item["pattern"], item["defrag"],
                      f"r{item['rep']}"])
    out = OUT / name
    done = out / "DONE.json"
    if done.exists():
        return "skipped"
    if out.exists():                       # leftover from an interrupted run: start over
        subprocess.run(["rm", "-rf", str(out)], check = True)
    out.mkdir(parents = True)
    for path, value in rs.KH_DEFAULT.items():
        rs.write(path, value)
    clean_memory()
    frag_proc, frag = None, None
    if item["cond"] == "fragmented":
        frag_proc, frag = start_fragmenter()
    try:
        buddy_before, before = buddy(), vmstat()
        started = time.monotonic()
        command = [sys.executable, "-B", "-m", "scripts.evaluation.driver",
                   f"--binary={item['test']}={rs.BIN / item['test']}",
                   "--results", str(out), "--cpu", rs.CPU, "--shrink_underused", "0",
                   "--regions", REGIONS, "--iterations", rs.ITER, "--repetitions", "1",
                   "--policy", item["policy"], "--defrag_schemes", item["defrag"],
                   "--use_zero_page", "0", "--pattern", item["pattern"]]
        with (out / "driver.log").open("w") as stream:
            code = subprocess.run(command, cwd = rs.ROOT, stdout = stream,
                                  stderr = subprocess.STDOUT).returncode
        seconds = round(time.monotonic() - started, 1)
        delta = {k: v - before.get(k, 0) for k, v in vmstat().items() if v - before.get(k, 0)}
    finally:
        if frag_proc:
            frag_proc.terminate()
            frag_proc.wait()
    status = {}
    for manifest in sorted(out.glob("*/manifest.json")):
        for sample in json.loads(manifest.read_text())["samples"]:
            status[sample["status"]] = status.get(sample["status"], 0) + 1
    done.write_text(json.dumps({
        "exp": EXP, "name": name, **item, "regions": int(REGIONS),
        "knobs": {str(p): v for p, v in rs.KH_DEFAULT.items()},
        "returncode": code, "seconds": seconds, "sample_status": status,
        "fragmenter": frag, "buddy_before": buddy_before, "vmstat_delta": delta,
    }, indent = 2))
    return f"rc={code} {status}"


def main() -> int:
    if not FRAGMENTER.exists():
        subprocess.run(["gcc", "-O2", "-Wall", "-o", str(FRAGMENTER), str(FRAGMENTER) + ".c"], check = True)
    OUT.mkdir(parents = True, exist_ok = True)
    rs.save_journal()
    items = schedule()
    rs.log(f"{EXP}: START, {len(items)} single-sample runs ({REPS} reps x clean/fragmented), "
           f"regions={REGIONS}, fragmenter reserve {RESERVE_MIB} MiB, compaction_proactiveness=0")
    started, failures = time.monotonic(), 0
    try:
        rs.write(rs.PARANOID, "2")
        rs.write(PROACTIVE, "0")
        for index, item in enumerate(items, 1):
            try:
                result = run_one(item)
            except Exception as error:     # one bad sample must not stop the experiment
                failures += 1
                result = f"ERROR {error!r}"
                rs.log(f"{EXP}: {item} -> {result}")
            print(f"[{index}/{len(items)}] {item} -> {result}", flush = True)
            if index % 44 == 0:
                rs.log(f"{EXP}: {index}/{len(items)} done, {failures} failures, "
                       f"{(time.monotonic() - started) / 60:.0f} min elapsed")
    except BaseException as error:
        rs.log(f"{EXP}: **ABORTED**: {error!r}")
        raise
    finally:
        rs.restore()
    rs.log(f"{EXP}: END, {len(items)} runs, {failures} failures, "
           f"{(time.monotonic() - started) / 60:.0f} min")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
