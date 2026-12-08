#!/usr/bin/env python3
"""Summarize E6 (THP configs x external benchmarks) into data/E6_summary.csv, data/E6_runs.csv
and E6_SUMMARY.md.  Usage: ../.venv-thp/bin/python thp_study/summarize_e6.py [results_dir]

Every metric is reduced to a median over repetitions and compared with `clean__never`
(4 KiB pages, clean memory): ratio = config / never. For time-like metrics < 1 is better;
for throughput metrics (gups, redis rps) > 1 is better - the `better` column says which.
"""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

import pandas as pd

STUDY = Path(__file__).resolve().parent
EXP = os.environ.get("E6_EXP", "E6_external")          # E8_bpf_fault -> data/E8_*.csv, E8_SUMMARY.md
TAG = EXP.split("_")[0]
RESULTS = Path(sys.argv[1]) if len(sys.argv) > 1 else STUDY / "results" / EXP
DATA = STUDY / "data"
BASE = "clean__never"
KERNELS = "?"


def metrics_of(case: str, m: dict) -> dict[str, float]:
    """Flatten one run's metrics to {metric: value}; every metric name says its direction."""
    out = {}
    if case == "gups":
        out["gups_update_s"] = m.get("update_s")
        out["gups_GUPS"] = m.get("gups")
        out["huge_MiB"] = m.get("max_anon_huge_kib", 0) / 1024
    elif case == "gapbs":
        for k in ("bfs", "pr", "cc"):
            r = m.get(k, {})
            out[f"gapbs_{k}_trial_s"] = r.get("steady_trial_s")
        out["huge_MiB"] = max(m.get(k, {}).get("max_anon_huge_kib", 0) for k in ("bfs", "pr", "cc")) / 1024
    elif case == "redis":
        for test in ("GET", "SET", "LRANGE_100 (first 100 elements)", "LPUSH"):
            t = m.get("tests", {}).get(test)
            if t:
                short = test.split()[0]
                out[f"redis_{short}_rps"] = t["rps"]
                out[f"redis_{short}_p99_ms"] = t["p99_latency_ms"]
        out["redis_fork_ms"] = m.get("latest_fork_usec", -1000) / 1000
        out["redis_rss_MiB"] = m.get("used_memory_rss", 0) / 2**20
        out["huge_MiB"] = m.get("max_anon_huge_kib", 0) / 1024
    elif case == "fleetbench":
        huge = 0
        for suite, r in m.items():
            if not isinstance(r, dict):
                continue
            huge = max(huge, r.get("max_anon_huge_kib", 0))
            for name, b in r.get("benchmarks", {}).items():
                out[f"fleet::{suite}::{name}"] = b["cpu_time"]
        out["huge_MiB"] = huge / 1024
    elif case == "graphbench":
        for tag in ("quotes", "algoreas"):
            r = m.get(tag, {})
            out[f"graphbench_{tag}_epoch_s"] = r.get("steady_epoch_s")
        out["huge_MiB"] = max(m.get(t, {}).get("max_anon_huge_kib", 0) for t in ("quotes", "algoreas")) / 1024
    stats = m.get("interpose")
    if stats is not None:   # LD_PRELOAD interposer: per-process counters, summed over the case's processes
        for key in ("created", "promoted_regions", "failed_regions", "create_failures", "collapse_backoffs", "mremap_merges", "bpf_published"):
            out[f"interpose_{key}"] = sum(s.get(key, 0) for s in stats.values())
        out["interpose_peak_live_MiB"] = max((s.get("peak_live_bytes", 0) for s in stats.values()), default = 0) / 2**20
    return {k: v for k, v in out.items() if v is not None}


def higher_is_better(metric: str) -> bool:
    return metric.endswith("_rps") or metric.endswith("_GUPS") or metric == "huge_MiB" or metric.startswith("interpose_")


def geomean(values) -> float:
    values = [v for v in values if v and v > 0 and not math.isnan(v)]
    return math.exp(sum(math.log(v) for v in values) / len(values)) if values else float("nan")


def main() -> int:
    rows = []
    for done in sorted(RESULTS.glob("*/DONE.json")):
        meta = json.loads(done.read_text())
        ok = meta["metrics"].get("rc") == 0
        for metric, value in metrics_of(meta["case"], meta["metrics"]).items():
            rows.append({"config": meta["config"], "case": meta["case"], "rep": meta["rep"], "ok": ok,
                         "metric": metric, "value": value, "fragmented": meta["fragmented"],
                         "compact_stall": meta["vmstat_delta"].get("compact_stall", 0),
                         "thp_fault_fallback": meta["vmstat_delta"].get("thp_fault_fallback", 0)})
    if not rows:
        print(f"no E6 runs under {RESULTS}")
        return 1
    global KERNELS
    # E6 runs predate the "kernel" field; all of them ran on 6.8.0-149-generic
    KERNELS = ", ".join(sorted({json.loads(d.read_text()).get("kernel", "6.8.0-149-generic") for d in RESULTS.glob("*/DONE.json")}))
    df = pd.DataFrame(rows)
    DATA.mkdir(exist_ok = True)
    df.to_csv(DATA / f"{TAG}_runs.csv", index = False)
    failed = df[~df.ok].groupby(["config", "case"]).rep.nunique()
    df = df[df.ok]

    med = df.groupby(["case", "metric", "config"]).agg(median = ("value", "median"), n = ("value", "size")).reset_index()
    base = med[med.config == BASE].set_index(["case", "metric"])["median"]
    med["ratio_vs_never"] = med.apply(lambda r: r["median"] / base.get((r["case"], r["metric"]), float("nan")), axis = 1)
    med["better"] = med.metric.map(lambda m: "higher" if higher_is_better(m) else "lower")
    med.to_csv(DATA / f"{TAG}_summary.csv", index = False)

    # fleetbench: one geomean ratio per suite + overall (cpu_time, lower is better)
    fleet = med[med.metric.str.startswith("fleet::")].copy()
    fleet["suite"] = fleet.metric.str.split("::").str[1]
    fleet_tab = fleet.groupby(["config", "suite"]).ratio_vs_never.apply(geomean).unstack()
    fleet_tab["ALL"] = fleet.groupby("config").ratio_vs_never.apply(geomean)

    configs = list(dict.fromkeys(json.loads((d / "DONE.json").read_text())["config"]
                                 for d in sorted(RESULTS.iterdir()) if (d / "DONE.json").exists()))
    order = [c for c in [BASE] + sorted(configs) if c in set(med.config)]
    order = list(dict.fromkeys(order))
    main_metrics = med[~med.metric.str.startswith("fleet::")]
    lines = [f"# {TAG} - THP configurations on the external benchmarks ({EXP}, kernel of the runs: {KERNELS})", "",
             f"Runs: {len(set(zip(df.config, df.case, df.rep)))} ok"
             + (f", failed (config/case: reps) {failed.to_dict()}" if len(failed) else "") + ".",
             f"Values are `median(config) / median({BASE})` over repetitions; `huge_MiB` is the absolute",
             "median peak AnonHugePages. Time-like metrics: < 1 is faster. `_rps` / `GUPS`: > 1 is better.", ""]
    for case in ("gups", "gapbs", "redis", "graphbench"):
        sub = main_metrics[(main_metrics.case == case) & ~main_metrics.metric.str.startswith("interpose_")]
        if sub.empty:
            continue
        ratio = sub[sub.metric != "huge_MiB"].pivot(index = "config", columns = "metric", values = "ratio_vs_never")
        huge = sub[sub.metric == "huge_MiB"].set_index("config")["median"].rename("huge_MiB")
        tab = ratio.join(huge).reindex([c for c in order if c in ratio.index or c in huge.index])
        lines += [f"## {case}", "", tab.round(3).reset_index().to_markdown(index = False), ""]
    if not fleet_tab.empty:
        lines += ["## fleetbench (geomean cpu_time ratio per suite; < 1 is faster)", "",
                  fleet_tab.reindex([c for c in order if c in fleet_tab.index]).round(3).reset_index()
                  .to_markdown(index = False), ""]
    # interposer counters are absolute (the baseline has none): median per run, summed over the case's processes
    inter = med[med.metric.str.startswith("interpose_")]
    if not inter.empty:
        tab = inter.pivot_table(index = ["case", "config"], columns = "metric", values = "median")
        tab.columns = [c.removeprefix("interpose_") for c in tab.columns]
        lines += ["## Interposer counters (absolute medians per run, summed over the case's processes)", "",
                  tab.round(0).reset_index().to_markdown(index = False), ""]
    base_abs = main_metrics[main_metrics.config == BASE][["case", "metric", "median", "n"]]
    lines += [f"## Absolute baseline ({BASE})", "", base_abs.round(3).to_markdown(index = False), ""]
    (STUDY / f"{TAG}_SUMMARY.md").write_text("\n".join(lines))
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
