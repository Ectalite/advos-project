#!/usr/bin/env python3
"""Does the kernel change the results? 6.8 (original runs) vs 6.17 (bpf_fault kernel).

  A. The project's workloads: results/E{1..4}_* (6.8) vs results/E{1..4}_*_k617 (6.17, run_study.py
     with STUDY_KERNEL_TAG=k617). Same configurations, same binaries, same CPU pinning.
  B. External benchmarks: data/E6_runs.csv (6.8) vs data/E8_runs.csv (6.17) on the configurations both
     contain (baselines + interposer selective). Part B is skipped until E8 has been summarized.

Every cell (one configuration of one workload) is reduced to the median over repetitions on each
kernel; ratio = 6.17 / 6.8. "speedup" is oriented so that > 1 means 6.17 is faster / better.
Outputs: data/K617_workloads.csv, data/K617_external.csv, KERNEL_617_COMPARISON.md.
Usage: ../.venv-thp/bin/python thp_study/compare_kernels.py [tag]   (tag default k617)
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

STUDY = Path(__file__).resolve().parent
sys.path.insert(0, str(STUDY))
import analyze  # noqa: E402  (sample loader of the original study)

TAG = sys.argv[1] if len(sys.argv) > 1 else "k617"
DATA = STUDY / "data"
OUT_MD = STUDY / "KERNEL_617_COMPARISON.md"
KEY = ["config", "test", "policy", "pattern", "defrag", "use_zero_page", "allocator", "regions"]
THRESH = 0.10          # a cell "changed" when the median moved by more than 10 %


def geomean(values) -> float:
    v = [x for x in values if x and x > 0 and math.isfinite(x)]
    return math.exp(sum(math.log(x) for x in v) / len(v)) if v else float("nan")


def fmt(x: float, digits: int = 3) -> str:
    return "n/a" if x is None or not math.isfinite(x) else f"{x:.{digits}f}"


# ------------------------------------------------------------------ A. project workloads
def workloads(lines: list[str]) -> None:
    df = analyze.load()
    df = df[df.status == "ok"].copy()
    df["kernel"] = np.where(df.exp.str.endswith(f"_{TAG}"), "6.17", "6.8")
    df["base_exp"] = df.exp.str.removesuffix(f"_{TAG}")
    retagged = sorted(df.loc[df.kernel == "6.17", "base_exp"].unique())
    lines += ["## A. Project workloads (E1-E4, `build/evaluation/release`)", ""]
    if not retagged:
        lines += [f"No `*_{TAG}` results yet.", ""]
        return
    df = df[df.base_exp.isin(retagged)]
    metrics = ["steady_ns_per_op", "cold_ns_per_page", "anon_huge_kib"]
    med = df.groupby(["base_exp", "kernel", *KEY], dropna = False)[metrics].median().reset_index()
    wide = med.pivot_table(index = ["base_exp", *KEY], columns = "kernel", values = metrics, dropna = False)
    wide.columns = [f"{m}@{k}" for m, k in wide.columns]
    wide = wide.reset_index()
    wide = wide.dropna(subset = ["steady_ns_per_op@6.8", "steady_ns_per_op@6.17"])
    for m in ("steady_ns_per_op", "cold_ns_per_page"):
        wide[f"{m}_ratio"] = wide[f"{m}@6.17"] / wide[f"{m}@6.8"]
    wide["huge_MiB@6.8"] = wide["anon_huge_kib@6.8"] / 1024
    wide["huge_MiB@6.17"] = wide["anon_huge_kib@6.17"] / 1024
    wide.to_csv(DATA / f"{TAG.upper()}_workloads.csv", index = False)

    lines += ["Ratio = 6.17 / 6.8 of the median (lower is better for both metrics). "
              f"\"changed\" = cells whose median moved by more than {THRESH:.0%}.", "",
              "| experiment | policy (E4: mTHP size) | cells | steady time ratio (geomean) | steady changed (faster / slower) "
              "| population time ratio (geomean) | population changed (faster / slower) | huge MiB 6.8 → 6.17 (median) |",
              "|---|---|---|---|---|---|---|---|"]
    wide["group"] = np.where(wide.base_exp == "E4_mthp", wide.config, wide.policy)
    for (exp, policy), g in wide.groupby(["base_exp", "group"]):
        s, c = g["steady_ns_per_op_ratio"], g["cold_ns_per_page_ratio"]
        lines.append(f"| {exp} | {policy} | {len(g)} | {fmt(geomean(s))} | {(s < 1 - THRESH).sum()} / {(s > 1 + THRESH).sum()} "
                     f"| {fmt(geomean(c))} | {(c < 1 - THRESH).sum()} / {(c > 1 + THRESH).sum()} "
                     f"| {g['huge_MiB@6.8'].median():.0f} → {g['huge_MiB@6.17'].median():.0f} |")
    lines.append("")
    top = wide.reindex(wide["steady_ns_per_op_ratio"].sub(1).abs().sort_values(ascending = False).index).head(12)
    lines += ["Largest steady-time changes:", "",
              "| experiment | config | test | policy | pattern | defrag | zero page | steady ns/op 6.8 → 6.17 | ratio | huge MiB 6.8 → 6.17 |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for _, r in top.iterrows():
        lines.append(f"| {r.base_exp} | {r.config} | {r.test} | {r.policy} | {r.pattern} | {r.defrag} | {r.use_zero_page} "
                     f"| {r['steady_ns_per_op@6.8']:.2f} → {r['steady_ns_per_op@6.17']:.2f} | {fmt(r['steady_ns_per_op_ratio'], 2)} "
                     f"| {r['huge_MiB@6.8']:.0f} → {r['huge_MiB@6.17']:.0f} |")
    lines.append("")
    # Same-kernel noise: E4 re-run on 6.8 a day later (STUDY_KERNEL_TAG=rerun68).
    full = analyze.load()
    full = full[full.status == "ok"]
    rerun = full[full.exp == "E4_mthp_rerun68"]
    if len(rerun):
        base = full[full.exp == "E4_mthp"]
        m = [base.groupby(KEY, dropna = False)[x].median() for x in ("steady_ns_per_op", "cold_ns_per_page")]
        n = [rerun.groupby(KEY, dropna = False)[x].median() for x in ("steady_ns_per_op", "cold_ns_per_page")]
        rs, rc = (n[0] / m[0]).dropna(), (n[1] / m[1]).dropna()
        lines += [f"**Same-kernel noise** (E4 re-run on 6.8 a day later, {len(rs)} cells): steady-time ratio "
                  f"geomean {geomean(rs):.3f}, 5-95 % range {rs.quantile(.05):.3f}-{rs.quantile(.95):.3f}, max {rs.max():.3f}; "
                  f"population-time ratio geomean {geomean(rc):.3f}, range {rc.quantile(.05):.3f}-{rc.quantile(.95):.3f}. "
                  "Kernel differences inside these bands are not distinguishable from run-to-run variation.", ""]
    noise = DATA / "E2_regions_1024_rerun_comparison.txt"
    if noise.exists():
        lines += [f"Noise reference: a same-kernel (6.8) re-run of E2 regions_1024 is in "
                  f"[data/{noise.name}](data/{noise.name}); differences of that size are not a kernel effect.", ""]


# ------------------------------------------------------------------ B. external benchmarks
def external(lines: list[str]) -> None:
    lines += ["## B. External benchmarks (E6 on 6.8 vs E8 on 6.17)", ""]
    old, new = DATA / "E6_runs.csv", DATA / "E8_runs.csv"
    if not new.exists():
        lines += ["E8 has not been summarized yet (`data/E8_runs.csv` missing).", ""]
        return
    a, b = pd.read_csv(old), pd.read_csv(new)
    a, b = a[a.ok == True], b[b.ok == True]  # noqa: E712
    common = sorted(set(a.config) & set(b.config))
    rows = []
    for kernel, d in (("6.8", a), ("6.17", b)):
        d = d[d.config.isin(common) & ~d.metric.str.startswith("interpose_")]
        m = d.groupby(["config", "case", "metric"]).value.median().rename(kernel)
        rows.append(m)
    wide = pd.concat(rows, axis = 1).dropna().reset_index()
    higher = (wide.metric.str.endswith("_rps") | wide.metric.str.endswith("_GUPS"))
    wide["ratio"] = wide["6.17"] / wide["6.8"]
    wide["speedup"] = np.where(higher, wide.ratio, 1 / wide.ratio)
    not_perf = wide.metric.isin(["huge_MiB", "redis_rss_MiB"]) | wide.metric.str.startswith("sys_")   # coverage / TLB / memory, not performance
    wide.loc[not_perf, "speedup"] = np.nan
    wide.to_csv(DATA / f"{TAG.upper()}_external.csv", index = False)
    perf = wide[~not_perf]
    lines += ["speedup = performance on 6.17 relative to 6.8 (> 1: 6.17 better), geometric mean over the case's "
              "metrics. E6 has 3 repetitions per cell, E8 3 as well.", ""]
    cases = sorted(perf.case.unique())
    lines += ["| config | " + " | ".join(cases) + " |", "|---|" + "---|" * len(cases)]
    for config in common:
        cells = []
        for case in cases:
            g = perf[(perf.config == config) & (perf.case == case)]
            cells.append(fmt(geomean(g.speedup), 2) if len(g) else "–")
        lines.append(f"| {config} | " + " | ".join(cells) + " |")
    lines.append("")
    huge = wide[wide.metric == "huge_MiB"]
    if len(huge):
        lines += ["Huge-page coverage (median MiB, 6.8 → 6.17):", "",
                  "| config | " + " | ".join(cases) + " |", "|---|" + "---|" * len(cases)]
        for config in common:
            cells = []
            for case in cases:
                g = huge[(huge.config == config) & (huge.case == case)]
                cells.append(f"{g['6.8'].iloc[0]:.0f} → {g['6.17'].iloc[0]:.0f}" if len(g) else "–")
            lines.append(f"| {config} | " + " | ".join(cells) + " |")
        lines.append("")
    lines += ["Note: E8's `interpose_selective` uses the interposer built with the 6.17 `MADV_COLLAPSE` EAGAIN "
              "backoff (BPF_FAULT_INSTALL_NOTES.md §7); E6's did not have it.", ""]


def main() -> int:
    lines = ["# Kernel 6.8 vs 6.17 (bpf_fault): do the results change?", "",
             "Generated by [compare_kernels.py](compare_kernels.py). 6.8 = original runs "
             "(6.8.0-149-generic); 6.17 = `6.17.0-bpf-fault+`, same machine, same binaries and settings.", ""]
    workloads(lines)
    external(lines)
    OUT_MD.write_text("\n".join(lines))
    print(f"wrote {OUT_MD}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
