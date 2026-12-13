#!/usr/bin/env python3
"""
E6 - kernel THP configurations on the external benchmarks.

Same harness as E1-E5 (run_study.py helpers): host knobs are journaled and restored,
progress goes to PROGRESS.md, every (config, case, repetition) is resumable through
its own DONE.json, and the schedule is shuffled with a fixed seed, all of repetition
r before repetition r + 1, so a partial run is still balanced.

The project's userfaultfd handler (`selective`, `selective_reclaim`) reaches the unmodified
binaries through the LD_PRELOAD interposer (src/interpose, build/interpose/libthp_interpose.so):
every malloc-family block and anonymous RW mmap >= 4 MiB becomes a thp_container with its own
handler. Those configurations (INTERPOSE_CONFIGS) run as a separate set: `E6_SET=interpose`
(pipeline4, after the kernel set). Host enabled=madvise (the handler's own setting), no app opt-in;
vm.unprivileged_userfaultfd=1 (the interposer's container copy also takes kernel-mode faults,
e.g. read() into a fresh buffer) is journaled and restored. fleetbench's tcmalloc (linked into the
executables) reserves 1 GiB PROT_NONE ranges and mprotect()s pieces read-write: the interposer adopts
each reservation as one container at its first writable mprotect.
GUPS uses bench_gups_st_dyn (the default build is static, LD_PRELOAD cannot reach it).

Cases (each run is a fresh process; the main workload process is pinned to CPU 3,
helpers / multi-threaded parts use CPUS_MT):
  gups        vMitosis GUPS, 8 GiB table, 2^30 updates; time of the update phase
  gapbs       bfs / pr / cc on a saved Kronecker graph (2^25 vertices, ~4.4 GB), 8 OpenMP threads
  redis       4M keys x 512 B, then GET/SET/INCR/LPUSH/LPOP/LRANGE_100 (rps, p50/p99) and a
              BGSAVE fork (latest_fork_usec)
  fleetbench  the 9 suites' default benchmark sets
  graphbench  GraphSAGE on the bluesky_quotes train graph (4 epochs, ~8 GB RSS; all 3 graphs
              need ~24 GB, too much for fragmented runs) and on 20k graphs of topologicalorder_easy

Configurations (see CONFIGS): clean memory - never, always, madvise without/with the app
opting in (glibc.malloc.hugetlb=1, MALLOC_CONF=thp:always, THP_MEM_ALLOC_ENABLE=1),
use_zero_page=1, Redis's own THP opt-out, each mTHP size; fragmented memory (E5
fragmenter, re-fragmented before every case run) - never, always x 5 defrag, madvise
(opt-in) x 5 defrag, and fast khugepaged with defrag=defer/never.
vm.compaction_proactiveness=0 for all of E6 (as E5), restored afterwards.
"""
from __future__ import annotations

import csv
import io
import json
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_study as rs  # noqa: E402
import run_fragmented as rf  # noqa: E402  (fragmenter, buddy/vmstat helpers, proactiveness journaling)

EXP = os.environ.get("E6_EXP", "E6_external")   # E8_bpf_fault: the 6.17 bpf_fault set (E6_SET=bpf617)
UFFD = Path("/proc/sys/vm/unprivileged_userfaultfd")
INTERPOSE_LIB = rs.ROOT / "build/interpose/libthp_interpose.so"
INTERPOSE_LIB_BPF = rs.ROOT / "build/interpose/libthp_interpose_bpf.so"   # src/interpose/bpf (bpf_fault kernel only)
# Google TCMalloc as a shared library for LD_PRELOAD (E10): built from fleetbench's pinned tcmalloc,
# `bazel build -c opt --symlink_prefix=/ //thp_tcmalloc_so:libtcmalloc.so` in ~/benchmarks/fleetbench, copied
# here. --symlink_prefix=/ matters: fleetbench is built with its clang config, and a plain `-c opt` build
# repoints fleetbench's bazel-bin symlink to k8-opt, where the fleetbench binaries do not exist.
TCMALLOC_LIB = Path.home() / "benchmarks/tcmalloc/libtcmalloc.so"
OUT = rs.RESULTS / EXP
B = Path.home() / "benchmarks"
CPU = "3"
CPUS_MT = "4-11"            # 8 threads for gapbs / torch
CPUS_CLIENT = "12-15"       # redis-benchmark client
REPS = int(os.environ.get("E6_REPS", "3"))
MTHP = [16, 32, 64, 128, 256, 512, 1024]
FAST_KH = {rs.KH / "scan_sleep_millisecs": "100", rs.KH / "pages_to_scan": "65536"}
PERF_EVENTS = "dTLB-loads,dTLB-load-misses,dTLB-stores,dTLB-store-misses,page-faults"


def _perf_bin() -> str:
    """Ubuntu's /usr/bin/perf is a wrapper that refuses to run on a kernel without its own linux-tools
    package (e.g. 6.17.0-bpf-fault+), so E8-E11 recorded no perf data. Any installed linux-tools perf
    works for these generic events on a newer kernel: use the newest one. THP_PERF overrides."""
    if os.environ.get("THP_PERF"):
        return os.environ["THP_PERF"]
    if subprocess.run(["perf", "--version"], capture_output = True).returncode == 0:
        return "perf"
    found = sorted(Path("/usr/lib/linux-tools").glob("*/perf"))
    return str(found[-1]) if found else "perf"


PERF_BIN = _perf_bin()
GUPS_GIB, GAPBS_SCALE, REDIS_KEYS, GB_ALGOREAS_GRAPHS = 8, 25, 4_000_000, 20000


# ------------------------------------------------------------------ configurations
def config(name, enabled, defrag = "madvise", frag = False, optin = False, zero = "0",
           mthp = None, kh = None, redis_thp_optout = False, cases = None, interpose = None, env = None,
           allocator = None, gapbs_threads = None):
    knobs = {**rs.KH_DEFAULT, **(kh or {}), rs.THP / "enabled": enabled, rs.THP / "defrag": defrag,
             rs.THP / "use_zero_page": zero}
    for size in rs.MTHP_SIZES:
        knobs[rs.THP / f"hugepages-{size}kB/enabled"] = (
            "always" if size == mthp else "never" if mthp or size != 2048 else "inherit")
    return {"name": name, "knobs": knobs, "fragmented": frag, "optin": optin,
            "redis_thp_optout": redis_thp_optout, "cases": cases, "interpose": interpose, "env": env or {},
            "allocator": allocator, "gapbs_threads": gapbs_threads}


DEFRAGS = ["always", "defer", "defer+madvise", "madvise", "never"]
CONFIGS = [
    config("clean__never", "never"),
    config("clean__always", "always"),
    config("clean__madvise", "madvise"),
    config("clean__madvise_optin", "madvise", optin = True),
    config("clean__always_zeropage1", "always", zero = "1"),
    config("clean__always_redis_default_optout", "always", redis_thp_optout = True, cases = ["redis"]),
    *[config(f"clean__mthp{s}k", "never", mthp = s) for s in MTHP],
    config("frag__never", "never", frag = True),
    *[config(f"frag__always__{d}", "always", d, frag = True) for d in DEFRAGS],
    *[config(f"frag__madvise_optin__{d}", "madvise", d, frag = True, optin = True) for d in DEFRAGS],
    config("frag__always__defer__khfast", "always", "defer", frag = True, kh = FAST_KH),
    config("frag__always__never__khfast", "always", "never", frag = True, kh = FAST_KH),
]
CASES = ["gups", "gapbs", "redis", "fleetbench", "graphbench"]
INTERPOSE_CASES = CASES
INTERPOSE_CONFIGS = [
    config(f"{mem}__interpose_{policy}", "madvise", frag = mem == "frag", interpose = policy, cases = INTERPOSE_CASES)
    for mem in ("clean", "frag") for policy in ("selective", "selective_reclaim")
]
# E8 (bpf_fault kernel, Linux 6.17): the main kernel baselines, the userfaultfd handler and its
# bpf_fault port, on clean and fragmented memory. Needs CAP_BPF + CAP_PERFMON in this process
# (ambient, inherited by every benchmark process) for the bpf configurations.
BPF617_CONFIGS = [
    config("clean__never", "never"),
    config("clean__always", "always"),
    config("clean__madvise_optin", "madvise", optin = True),
    config("frag__never", "never", frag = True),
    config("frag__always__always", "always", "always", frag = True),
    config("frag__madvise_optin__madvise", "madvise", "madvise", frag = True, optin = True),
    *[config(f"{mem}__interpose_{policy}", "madvise", frag = mem == "frag", interpose = policy, cases = INTERPOSE_CASES)
      for mem in ("clean", "frag") for policy in ("selective", "bpf")],
]
# E9 (6.17): the same handlers with the policy removed: thresholds of 1 page, so every 2 MiB region is
# promoted (MADV_COLLAPSE) at its first fault. Same tracking + promotion machinery as E8's selective / bpf,
# no selection -> E8 vs E9 isolates the value of the policy; E9 vs kernel `always` the cost of the handler.
EAGER = {"THP_DENSITY_THRESHOLD_PAGES": "1", "THP_RUN_THRESHOLD_PAGES": "1"}
EAGER617_CONFIGS = [
    config(f"{mem}__interpose_{policy}_eager", "madvise", frag = mem == "frag", interpose = policy,
           cases = INTERPOSE_CASES, env = EAGER)
    for mem in ("clean", "frag") for policy in ("selective", "bpf")
]
# E10 (allocators): glibc malloc vs Google TCMalloc (LD_PRELOAD) under identical THP settings - never,
# always, madvise without opt-in (does the allocator ask for huge pages itself?) and the interposer's
# selective handler - on the two malloc-driven C/C++ cases (GUPS dynamic build, GAPBS). Clean memory.
ALLOC617_CONFIGS = [
    config(f"clean__{alloc}__{name}", enabled, cases = ["gups", "gapbs"], interpose = interpose,
           allocator = None if alloc == "glibc" else alloc)
    for alloc in ("glibc", "tcmalloc")
    for name, enabled, interpose in (("never", "never", None), ("always", "always", None),
                                     ("madvise", "madvise", None), ("interpose_selective", "madvise", "selective"))
]
# E11 (threads): GAPBS with 1 / 2 / 4 / 8 OpenMP threads under never, always and the selective handler.
THREADS617_CONFIGS = [
    config(f"clean__t{threads}__{name}", enabled, cases = ["gapbs"], interpose = interpose, gapbs_threads = threads)
    for threads in (1, 2, 4, 8)
    for name, enabled, interpose in (("never", "never", None), ("always", "always", None),
                                     ("interpose_selective", "madvise", "selective"))
]
# K73 (mainline 7.3, no bpf_fault): the clean-memory kernel baselines + the userfaultfd handler, to compare
# with the same configurations on 6.17 (E8perf_clean, which also has perf counters).
K73_CONFIGS = [c for c in BPF617_CONFIGS
               if c["name"] in ("clean__never", "clean__always", "clean__madvise_optin", "clean__interpose_selective")]
# E14: the external set on clean memory with the handler at the old (384/256) and new (256/64) thresholds.
NEWPOL_CONFIGS = [
    config("clean__never", "never"),
    config("clean__always", "always"),
    *[config(f"clean__interpose_selective_t{d}_{r}", "madvise", interpose = "selective", cases = INTERPOSE_CASES,
             env = {"THP_DENSITY_THRESHOLD_PAGES": str(d), "THP_RUN_THRESHOLD_PAGES": str(r)})
      for d, r in ((384, 256), (256, 64))],
]
E6_SET = os.environ.get("E6_SET", "kernel")
if E6_SET == "bpf617":
    CONFIGS = BPF617_CONFIGS
elif E6_SET == "eager617":
    CONFIGS = EAGER617_CONFIGS
elif E6_SET == "alloc617":
    CONFIGS = ALLOC617_CONFIGS
elif E6_SET == "threads617":
    CONFIGS = THREADS617_CONFIGS
elif E6_SET == "k73":
    CONFIGS = K73_CONFIGS
elif E6_SET == "newpol":
    CONFIGS = NEWPOL_CONFIGS
elif E6_SET == "interpose":
    CONFIGS = INTERPOSE_CONFIGS
elif E6_SET == "all":
    CONFIGS = CONFIGS + INTERPOSE_CONFIGS
if any(c["interpose"] for c in CONFIGS):
    _managed_e6 = rs.managed_paths
    rs.managed_paths = lambda: [*_managed_e6(), UFFD]   # journaled + restored with the rest


# ------------------------------------------------------------------ measurement helpers
class HugeSampler(threading.Thread):
    """Poll AnonHugePages / Rss of one pid (smaps_rollup) every 0.25 s; keep the maximum."""

    def __init__(self, pid: int):
        super().__init__(daemon = True)
        self.pid, self.stop, self.max_huge_kib, self.max_rss_kib = pid, threading.Event(), 0, 0

    def run(self):
        path = Path(f"/proc/{self.pid}/smaps_rollup")
        while not self.stop.is_set():
            try:
                text = path.read_text()
            except OSError:
                return
            for line in text.splitlines():
                if line.startswith("AnonHugePages:"):
                    self.max_huge_kib = max(self.max_huge_kib, int(line.split()[1]))
                elif line.startswith("Rss:"):
                    self.max_rss_kib = max(self.max_rss_kib, int(line.split()[1]))
            self.stop.wait(0.25)

    def result(self):
        self.stop.set()
        self.join(2)
        return {"max_anon_huge_kib": self.max_huge_kib, "max_rss_kib": self.max_rss_kib}


def perf_attach(pid: int, out: Path) -> subprocess.Popen:
    """perf stat -p exits by itself when the target exits."""
    return subprocess.Popen([PERF_BIN, "stat", "-x,", "-e", PERF_EVENTS, "-p", str(pid), "-o", str(out)],
                            stdout = subprocess.DEVNULL, stderr = subprocess.DEVNULL)


def perf_read(out: Path) -> dict:
    result = {}
    if not out.exists():
        return result
    for line in out.read_text().splitlines():
        parts = line.split(",")
        if len(parts) > 3 and parts[0] and parts[0][0].isdigit():
            result[parts[2]] = int(float(parts[0]))
    return result


def run_process(cmd, out_dir: Path, tag: str, env: dict, timeout: float, cwd = None) -> dict:
    """Run one workload process with perf + AnonHugePages sampling; output to <tag>.log."""
    started = time.monotonic()
    with (out_dir / f"{tag}.log").open("w") as log:
        proc = subprocess.Popen(cmd, stdout = log, stderr = subprocess.STDOUT, env = env, cwd = cwd)
        perf = perf_attach(proc.pid, out_dir / f"{tag}.perf")
        sampler = HugeSampler(proc.pid)
        sampler.start()
        try:
            rc = proc.wait(timeout = timeout)
        except subprocess.TimeoutExpired:
            proc.kill()
            rc = "timeout"
            proc.wait()
        mem = sampler.result()
        try:
            perf.wait(10)
        except subprocess.TimeoutExpired:
            perf.kill()
    return {"rc": rc, "seconds": round(time.monotonic() - started, 3), **mem,
            "perf": perf_read(out_dir / f"{tag}.perf")}


def base_env(cfg, out) -> dict:
    env = dict(os.environ)
    env.pop("GLIBC_TUNABLES", None)
    for key in ("LD_PRELOAD", "THP_INTERPOSE_POLICY", "THP_INTERPOSE_STATS"):
        env.pop(key, None)
    if cfg.get("interpose"):
        env["LD_PRELOAD"] = str(INTERPOSE_LIB_BPF if cfg["interpose"] == "bpf" else INTERPOSE_LIB)
        env["THP_INTERPOSE_POLICY"] = cfg["interpose"]
        env["THP_INTERPOSE_STATS"] = str(out / "interpose")   # one <out>/interpose.<pid> per process
    # E6-E11 were measured with the handler's old 384/256 thresholds; pin them so re-runs match
    # (the interposer default became 256/64 after the E13 sweep).
    env.setdefault("THP_DENSITY_THRESHOLD_PAGES", "384")
    env.setdefault("THP_RUN_THRESHOLD_PAGES", "256")
    env.update(cfg.get("env") or {})                           # per-config overrides (E9: handler thresholds)
    if cfg.get("allocator") == "tcmalloc":                     # E10: TCMalloc first, the interposer (if any) after:
        env["LD_PRELOAD"] = " ".join(filter(None, [str(TCMALLOC_LIB), env.get("LD_PRELOAD")]))   # it adopts tcmalloc's reservations
    if cfg["optin"]:
        env["GLIBC_TUNABLES"] = "glibc.malloc.hugetlb=1"   # glibc malloc madvises its heap/mmaps
        env["MALLOC_CONF"] = "thp:always"                   # jemalloc (redis)
        env["THP_MEM_ALLOC_ENABLE"] = "1"                   # PyTorch CPU allocator
    return env


def pin(cpus: str) -> list[str]:
    return ["taskset", "-c", cpus]


# ------------------------------------------------------------------ cases
def case_gups(cfg, out: Path) -> dict:
    ready = Path("/tmp/alloctest-bench.ready")
    ready.unlink(missing_ok = True)
    env = base_env(cfg, out)
    log = (out / "gups.log").open("w")
    t0 = time.monotonic()
    proc = subprocess.Popen([*pin(CPU), str(B / "vmitosis-workloads/bin" / ("bench_gups_st_dyn" if cfg.get("interpose") or cfg.get("allocator") else "bench_gups_st")), str(GUPS_GIB)],
                            stdout = log, stderr = subprocess.STDOUT, env = env)
    sampler = HugeSampler(proc.pid)
    sampler.start()
    while not ready.exists() and proc.poll() is None and time.monotonic() - t0 < 900:
        time.sleep(0.05)
    t_ready = time.monotonic()
    perf = perf_attach(proc.pid, out / "gups.perf")       # update phase only
    try:
        rc = proc.wait(timeout = 3600)
    except subprocess.TimeoutExpired:
        proc.kill(); proc.wait(); rc = "timeout"
    t_end = time.monotonic()
    mem = sampler.result()
    perf.wait(10)
    log.close()
    update_s = t_end - t_ready
    return {"rc": rc, "table_gib": GUPS_GIB, "init_s": round(t_ready - t0, 3), "update_s": round(update_s, 3),
            "gups": round((1 << 30) / update_s / 1e9, 5) if rc == 0 else None, **mem,
            "perf": perf_read(out / "gups.perf")}


def gapbs_graph() -> Path:
    graph = B / "gapbs" / "graphs" / f"kron{GAPBS_SCALE}.sg"
    if not graph.exists():
        tmp = graph.with_suffix(".tmp")
        subprocess.run([str(B / "gapbs/converter"), "-g", str(GAPBS_SCALE), "-b", str(tmp)], check = True,
                       stdout = subprocess.DEVNULL)
        tmp.rename(graph)
    return graph


def case_gapbs(cfg, out: Path) -> dict:
    graph, result = gapbs_graph(), {}
    threads = cfg.get("gapbs_threads") or 8                     # E11: thread-count sweep
    cpus = CPUS_MT if threads == 8 else f"4-{3 + threads}"
    env = {**base_env(cfg, out), "OMP_NUM_THREADS": str(threads), "OMP_PROC_BIND": "true"}
    for kernel, trials in (("bfs", 8), ("pr", 4), ("cc", 6)):
        r = run_process([*pin(cpus), str(B / "gapbs" / kernel), "-f", str(graph), "-n", str(trials)],
                        out, f"gapbs_{kernel}", env, 1800)
        text = (out / f"gapbs_{kernel}.log").read_text()
        times = [float(x) for x in re.findall(r"Trial Time:\s+([0-9.]+)", text)]
        read = re.search(r"Read Time:\s+([0-9.]+)", text)
        r.update({"trial_s": times, "steady_trial_s": (sorted(times[1:])[len(times[1:]) // 2] if len(times) > 1 else None),
                  "read_s": float(read.group(1)) if read else None})
        result[kernel] = r
    result["rc"] = 0 if all(result[k]["rc"] == 0 for k in ("bfs", "pr", "cc")) else 1
    return result


def redis_cli(port, *args) -> str:
    return subprocess.run(["redis-cli", "-p", str(port), *args], capture_output = True, text = True,
                          timeout = 120).stdout


def case_redis(cfg, out: Path) -> dict:
    port, rdb_dir = 6399, out / "rdb"
    rdb_dir.mkdir(exist_ok = True)
    env = base_env(cfg, out)
    cmd = [*pin(CPU), "redis-server", "--port", str(port), "--save", "", "--appendonly", "no",
           "--dir", str(rdb_dir), "--disable-thp", "yes" if cfg["redis_thp_optout"] else "no"]
    log = (out / "redis-server.log").open("w")
    server = subprocess.Popen(cmd, stdout = log, stderr = subprocess.STDOUT, env = env)
    result, perf = {"rc": 1}, None
    try:
        for _ in range(100):
            if "PONG" in redis_cli(port, "ping"):
                break
            time.sleep(0.1)
        sampler = HugeSampler(server.pid)
        sampler.start()
        perf = perf_attach(server.pid, out / "redis.perf")
        bench = ["redis-benchmark", "-p", str(port), "--csv", "-r", str(REDIS_KEYS), "-d", "512"]
        t0 = time.monotonic()
        subprocess.run([*pin(CPUS_CLIENT), *bench, "-t", "set", "-n", str(REDIS_KEYS * 2), "-c", "50", "-P", "16"],
                       stdout = subprocess.DEVNULL, stderr = subprocess.DEVNULL, timeout = 900, check = True)
        populate_s = time.monotonic() - t0
        res = subprocess.run([*pin(CPUS_CLIENT), *bench, "-t", "get,set,incr,lpush,lpop,lrange_100",
                              "-n", "1000000", "-c", "50"], capture_output = True, text = True, timeout = 1800)
        (out / "redis-benchmark.csv").write_text(res.stdout)
        tests = {row["test"]: {k: float(v) for k, v in row.items() if k != "test"}
                 for row in csv.DictReader(io.StringIO(res.stdout))}
        redis_cli(port, "bgsave")
        for _ in range(600):
            time.sleep(0.5)
            persistence = redis_cli(port, "info", "persistence")
            if "rdb_bgsave_in_progress:0" in persistence:
                break
        info = dict(line.split(":", 1) for line in (redis_cli(port, "info", "all")).splitlines() if ":" in line)
        mem = sampler.result()
        result = {"rc": 0 if tests else 1, "populate_s": round(populate_s, 3), "tests": tests,
                  "latest_fork_usec": int(info.get("latest_fork_usec", "-1")),
                  "rdb_last_bgsave_status": info.get("rdb_last_bgsave_status", "?").strip(),
                  "used_memory_rss": int(info.get("used_memory_rss", "0")),
                  "mem_fragmentation_ratio": float(info.get("mem_fragmentation_ratio", "0")), **mem}
    finally:
        redis_cli(port, "shutdown", "nosave")
        try:
            server.wait(60)
        except subprocess.TimeoutExpired:
            server.kill()
        log.close()
        if perf:
            try:
                perf.wait(10)
            except subprocess.TimeoutExpired:
                perf.kill()
        result["perf"] = perf_read(out / "redis.perf")
        shutil.rmtree(rdb_dir, ignore_errors = True)
    return result


FLEET = ["proto/proto_benchmark", "swissmap/swissmap_benchmark", "libc/mem_benchmark",
         "tcmalloc/empirical_driver", "compression/compression_benchmark", "hashing/hashing_benchmark",
         "stl/cord_benchmark", "rpc/rpc_benchmark", "simd/simd_benchmark"]


def case_fleetbench(cfg, out: Path) -> dict:
    env = {**base_env(cfg, out), "GLIBC_TUNABLES": ":".join(
        x for x in (base_env(cfg, out).get("GLIBC_TUNABLES"), "glibc.pthread.rseq=0") if x)}
    result, ok = {}, True
    for target in FLEET:
        name = target.split("/")[0]
        json_out = out / f"fleet_{name}.json"
        r = run_process([*pin(CPU), str(B / "fleetbench/bazel-bin/fleetbench" / target),
                         "--benchmark_min_time=1s", "--benchmark_format=console",
                         f"--benchmark_out={json_out}", "--benchmark_out_format=json"],
                        out, f"fleet_{name}", env, 1800)
        if json_out.exists():
            data = json.loads(json_out.read_text())
            r["benchmarks"] = {b["name"]: {"real_time": b["real_time"], "cpu_time": b["cpu_time"],
                                           "time_unit": b["time_unit"]}
                               for b in data.get("benchmarks", []) if b.get("run_type") != "aggregate"}
        ok &= r["rc"] == 0 and bool(r.get("benchmarks"))
        result[name] = r
    result["rc"] = 0 if ok else 1
    return result


def case_graphbench(cfg, out: Path) -> dict:
    env = base_env(cfg, out)
    result = {}
    for tag, args in (("quotes", ["bluesky_quotes", "4", "1"]),
                      ("algoreas", ["topologicalorder_easy", "3", str(GB_ALGOREAS_GRAPHS)])):
        r = run_process([*pin(CPUS_MT), str(Path.home() / "gb-env/bin/python"), "gb_workload.py", *args],
                        out, f"graphbench_{tag}", {**env, "OMP_NUM_THREADS": "8"}, 1800, cwd = B / "graphbench")
        text = (out / f"graphbench_{tag}.log").read_text()
        epochs = [float(x) for x in re.findall(r"^epoch \d+ ([0-9.]+)s", text, re.M)]
        r.update({"epoch_s": epochs, "steady_epoch_s": (sorted(epochs[1:])[len(epochs[1:]) // 2]
                                                         if len(epochs) > 1 else None)})
        result[tag] = r
    result["rc"] = 0 if all(result[t]["rc"] == 0 and result[t]["steady_epoch_s"] for t in ("quotes", "algoreas")) else 1
    return result


CASE_FN = {"gups": case_gups, "gapbs": case_gapbs, "redis": case_redis,
           "fleetbench": case_fleetbench, "graphbench": case_graphbench}


# ------------------------------------------------------------------ driver
def schedule() -> list[tuple[dict, str, int]]:
    items = [(cfg, case, rep) for rep in range(REPS) for cfg in CONFIGS for case in CASES
             if not cfg["cases"] or case in cfg["cases"]]
    random.Random(477).shuffle(items)
    return sorted(items, key = lambda i: i[2])


def run_one(cfg, case, rep) -> str:
    name = f"{cfg['name']}__{case}__r{rep}"
    out = OUT / name
    done = out / "DONE.json"
    if done.exists():
        return "skipped"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents = True)
    for path, value in cfg["knobs"].items():
        rs.write(path, value)
    rf.clean_memory()
    frag_proc, frag = None, None
    if cfg["fragmented"]:
        frag_proc, frag = rf.start_fragmenter()          # leaves enabled=madvise, defrag=never
        for path in (rs.THP / "enabled", rs.THP / "defrag"):
            rs.write(path, cfg["knobs"][path])           # back to this config before the workload starts
    try:
        buddy_before, before, started = rf.buddy(), rf.vmstat(), time.monotonic()
        try:
            metrics = CASE_FN[case](cfg, out)
        except Exception as error:   # keep going: one broken case must not stop E6
            metrics = {"rc": "error", "error": repr(error)}
        seconds = round(time.monotonic() - started, 1)
        delta = {k: v - before.get(k, 0) for k, v in rf.vmstat().items() if v - before.get(k, 0)}
    finally:
        if frag_proc:
            frag_proc.terminate()
            frag_proc.wait()
    if cfg.get("interpose"):
        stats = {}
        for f in sorted(out.glob("interpose.*")):
            try:
                stats[f.name] = json.loads(f.read_text())
            except (OSError, ValueError):
                pass
        metrics["interpose"] = stats
    done.write_text(json.dumps({
        "exp": EXP, "kernel": os.uname().release, "name": name, "config": cfg["name"], "case": case, "rep": rep,
        "knobs": {str(p): v for p, v in cfg["knobs"].items()}, "fragmented": cfg["fragmented"],
        "optin": cfg["optin"], "redis_thp_optout": cfg["redis_thp_optout"], "interpose": cfg.get("interpose"),
        "allocator": cfg.get("allocator") or "default", "gapbs_threads": cfg.get("gapbs_threads"),
        "seconds": seconds,
        "fragmenter": frag, "buddy_before": buddy_before, "vmstat_delta": delta, "metrics": metrics,
    }, indent = 2, default = str))
    return f"rc={metrics.get('rc')} {seconds}s"


def main() -> int:
    only = set(sys.argv[1:])            # optional filters: config names and/or case names (for testing)
    items = [i for i in schedule() if not only or i[0]["name"] in only or i[1] in only]
    OUT.mkdir(parents = True, exist_ok = True)
    rs.save_journal()
    rs.log(f"{EXP}: START, {len(items)} runs ({len(CONFIGS)} configs, {len(CASES)} cases, {REPS} reps"
           f"{', filtered' if only else ''}); compaction_proactiveness=0")
    started, failures, durations = time.monotonic(), 0, []
    try:
        rs.write(rs.PARANOID, "2")
        rs.write(rf.PROACTIVE, "0")
        if any(c["interpose"] for c in CONFIGS):
            if not INTERPOSE_LIB.exists():
                raise RuntimeError(f"{INTERPOSE_LIB} missing: run make -C src/interpose")
            if any(c["interpose"] == "bpf" for c in CONFIGS):
                if not INTERPOSE_LIB_BPF.exists():
                    raise RuntimeError(f"{INTERPOSE_LIB_BPF} missing: run make -C src/interpose/bpf")
                if "bpf-fault" not in os.uname().release:
                    raise RuntimeError(f"bpf configurations need the bpf_fault kernel, running {os.uname().release}")
            rs.write(UFFD, "1")
        if any(c.get("allocator") == "tcmalloc" for c in CONFIGS) and not TCMALLOC_LIB.exists():
            raise RuntimeError(f"{TCMALLOC_LIB} missing (see TCMALLOC_LIB)")
        gapbs_graph()
        for index, (cfg, case, rep) in enumerate(items, 1):
            t0 = time.monotonic()
            try:
                result = run_one(cfg, case, rep)
            except Exception as error:
                result = f"ERROR {error!r}"
            if "rc=0" not in result and result != "skipped":
                failures += 1
                rs.log(f"{EXP}: {cfg['name']}/{case}/r{rep} -> {result}")
            if result != "skipped":
                durations.append(time.monotonic() - t0)
            print(f"[{index}/{len(items)}] {cfg['name']} {case} r{rep} -> {result}", flush = True)
            if index % 25 == 0:
                eta = (sum(durations) / max(len(durations), 1)) * (len(items) - index) / 3600
                rs.log(f"{EXP}: {index}/{len(items)} done, {failures} failures, "
                       f"{(time.monotonic() - started) / 3600:.1f} h elapsed, ETA {eta:.1f} h")
    except BaseException as error:
        rs.log(f"{EXP}: **ABORTED**: {error!r}")
        raise
    finally:
        rs.restore()
    rs.log(f"{EXP}: END, {len(items)} runs, {failures} failures, {(time.monotonic() - started) / 3600:.1f} h")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
