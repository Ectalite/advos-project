#!/usr/bin/env python3
"""Does the kernel change the results? 6.8 (original runs) vs 6.17 (bpf_fault kernel).

  A. The project's workloads: results/E{1..4}_* (6.8) vs results/E{1..4}_*_k617 (6.17, run_study.py
     with STUDY_KERNEL_TAG=k617). Same configurations, same binaries, same CPU pinning.
  B. External benchmarks: data/E6_runs.csv (6.8) vs data/E8_runs.csv (6.17) on the configurations both
     contain (baselines + interposer selective). Part B is skipped until E8 has been summarized.

Every cell (one configuration of one workload) is reduced to the median over repetitions on each
kernel; ratio = 6.17 / 6.8. "speedup" is oriented so that > 1 means 6.17 is faster / better.
Outputs: data/K617_workloads.csv, data/K617_external.csv, KERNEL_617_COMPARISON.md
(other tags: data/<TAG>_vs_<REF>_*.csv, KERNEL_<TAG>_vs_<REF>_COMPARISON.md).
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

# Usage: compare_kernels.py [tag [label [ref_tag ref_label [ext_new ext_ref]]]]
#   default: k617 "6.17" vs the untagged original runs "6.8", externals E8 vs E6.
#   7.3 vs 6.17: compare_kernels.py k73 7.3 k617 6.17 K73ext E8perf
ARGS = sys.argv[1:]
TAG = ARGS[0] if len(ARGS) > 0 else "k617"
NEW = ARGS[1] if len(ARGS) > 1 else "6.17"
REF_TAG = ARGS[2] if len(ARGS) > 2 else ""            # "" = the original (untagged) runs
OLD = ARGS[3] if len(ARGS) > 3 else "6.8"
EXT_NEW = ARGS[4] if len(ARGS) > 4 else "E8"            # data/<EXT_NEW>_runs.csv (summarize_e6.py TAG)
EXT_OLD = ARGS[5] if len(ARGS) > 5 else "E6"
DATA = STUDY / "data"
STEM = "K617" if TAG == "k617" and not REF_TAG else f"{TAG.upper()}_vs_{(REF_TAG or 'k68').upper()}"
OUT_MD = STUDY / ("KERNEL_617_COMPARISON.md" if STEM == "K617" else f"KERNEL_{STEM}_COMPARISON.md")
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
    is_new = df.exp.str.endswith(f"_{TAG}")
    is_ref = df.exp.str.endswith(f"_{REF_TAG}") if REF_TAG else ~df.exp.str.contains(r"_k\d|_rerun", regex = True)
    df = df[is_new | is_ref].copy()
    df["kernel"] = np.where(df.exp.str.endswith(f"_{TAG}"), NEW, OLD)
    df["base_exp"] = df.exp.str.removesuffix(f"_{TAG}")
    if REF_TAG:
        df["base_exp"] = df.base_exp.str.removesuffix(f"_{REF_TAG}")
    retagged = sorted(df.loc[df.kernel == NEW, "base_exp"].unique())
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
    wide = wide.dropna(subset = [f"steady_ns_per_op@{OLD}", f"steady_ns_per_op@{NEW}"])
    for m in ("steady_ns_per_op", "cold_ns_per_page"):
        wide[f"{m}_ratio"] = wide[f"{m}@{NEW}"] / wide[f"{m}@{OLD}"]
    wide[f"huge_MiB@{OLD}"] = wide[f"anon_huge_kib@{OLD}"] / 1024
    wide[f"huge_MiB@{NEW}"] = wide[f"anon_huge_kib@{NEW}"] / 1024
    wide.to_csv(DATA / f"{STEM}_workloads.csv", index = False)

    lines += [f"Ratio = {NEW} / {OLD} of the median (lower is better for both metrics). "
              f"\"changed\" = cells whose median moved by more than {THRESH:.0%}.", "",
              "| experiment | policy (E4: mTHP size) | cells | steady time ratio (geomean) | steady changed (faster / slower) "
              f"| population time ratio (geomean) | population changed (faster / slower) | huge MiB {OLD} → {NEW} (median) |",
              "|---|---|---|---|---|---|---|---|"]
    wide["group"] = np.where(wide.base_exp == "E4_mthp", wide.config, wide.policy)
    for (exp, policy), g in wide.groupby(["base_exp", "group"]):
        s, c = g["steady_ns_per_op_ratio"], g["cold_ns_per_page_ratio"]
        lines.append(f"| {exp} | {policy} | {len(g)} | {fmt(geomean(s))} | {(s < 1 - THRESH).sum()} / {(s > 1 + THRESH).sum()} "
                     f"| {fmt(geomean(c))} | {(c < 1 - THRESH).sum()} / {(c > 1 + THRESH).sum()} "
                     f"| {g[f'huge_MiB@{OLD}'].median():.0f} → {g[f'huge_MiB@{NEW}'].median():.0f} |")
    lines.append("")
    top = wide.reindex(wide["steady_ns_per_op_ratio"].sub(1).abs().sort_values(ascending = False).index).head(12)
    lines += ["Largest steady-time changes:", "",
              f"| experiment | config | test | policy | pattern | defrag | zero page | steady ns/op {OLD} → {NEW} | ratio | huge MiB {OLD} → {NEW} |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for _, r in top.iterrows():
        lines.append(f"| {r.base_exp} | {r.config} | {r.test} | {r.policy} | {r.pattern} | {r.defrag} | {r.use_zero_page} "
                     f"| {r[f'steady_ns_per_op@{OLD}']:.2f} → {r[f'steady_ns_per_op@{NEW}']:.2f} | {fmt(r['steady_ns_per_op_ratio'], 2)} "
                     f"| {r[f'huge_MiB@{OLD}']:.0f} → {r[f'huge_MiB@{NEW}']:.0f} |")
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
    lines += [f"## B. External benchmarks ({EXT_OLD} on {OLD} vs {EXT_NEW} on {NEW})", ""]
    old, new = DATA / f"{EXT_OLD}_runs.csv", DATA / f"{EXT_NEW}_runs.csv"
    if not new.exists():
        lines += [f"{EXT_NEW} has not been summarized yet (`data/{EXT_NEW}_runs.csv` missing).", ""]
        return
    a, b = pd.read_csv(old), pd.read_csv(new)
    a, b = a[a.ok == True], b[b.ok == True]  # noqa: E712
    common = sorted(set(a.config) & set(b.config))
    rows = []
    for kernel, d in ((OLD, a), (NEW, b)):
        d = d[d.config.isin(common) & ~d.metric.str.startswith("interpose_")]
        m = d.groupby(["config", "case", "metric"]).value.median().rename(kernel)
        rows.append(m)
    wide = pd.concat(rows, axis = 1).dropna().reset_index()
    higher = (wide.metric.str.endswith("_rps") | wide.metric.str.endswith("_GUPS"))
    wide["ratio"] = wide[NEW] / wide[OLD]
    wide["speedup"] = np.where(higher, wide.ratio, 1 / wide.ratio)
    not_perf = wide.metric.isin(["huge_MiB", "redis_rss_MiB"]) | wide.metric.str.startswith("sys_")   # coverage / TLB / memory, not performance
    wide.loc[not_perf, "speedup"] = np.nan
    wide.to_csv(DATA / f"{STEM}_external.csv", index = False)
    perf = wide[~not_perf]
    lines += [f"speedup = performance on {NEW} relative to {OLD} (> 1: {NEW} better), geometric mean over the case's "
              f"metrics. 3 repetitions per cell on both kernels.", ""]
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
        lines += [f"Huge-page coverage (median MiB, {OLD} → {NEW}):", "",
                  "| config | " + " | ".join(cases) + " |", "|---|" + "---|" * len(cases)]
        for config in common:
            cells = []
            for case in cases:
                g = huge[(huge.config == config) & (huge.case == case)]
                cells.append(f"{g[OLD].iloc[0]:.0f} → {g[NEW].iloc[0]:.0f}" if len(g) else "–")
            lines.append(f"| {config} | " + " | ".join(cells) + " |")
        lines.append("")
    if EXT_OLD == "E6":
        lines += ["Note: E8's `interpose_selective` uses the interposer built with the 6.17 `MADV_COLLAPSE` EAGAIN "
                  "backoff (BPF_FAULT_INSTALL_NOTES.md §7); E6's did not have it.", ""]
    sysm = wide[wide.metric.str.startswith("sys_")]
    if len(sysm):
        lines += [f"TLB / faults / RSS (median, {OLD} → {NEW}; whole-process perf counters):", "",
                  "| config | case | metric | " + OLD + " | " + NEW + " | ratio |", "|---|---|---|---|---|---|"]
        for _, r in sysm.sort_values(["case", "config", "metric"]).iterrows():
            lines.append(f"| {r.config} | {r.case} | {r.metric} | {r[OLD]:.4g} | {r[NEW]:.4g} | {fmt(r.ratio, 2)} |")
        lines.append("")


def main() -> int:
    if TAG == "k617":
        lines = ["# Kernel 6.8 vs 6.17 (bpf_fault): do the results change?", "",
                 "Generated by [compare_kernels.py](compare_kernels.py). 6.8 = original runs "
                 "(6.8.0-149-generic); 6.17 = `6.17.0-bpf-fault+`, same machine, same binaries and settings.", ""]
    else:
        lines = [f"# Kernel {OLD} vs {NEW}: do the results change?", "",
                 f"Generated by `compare_kernels.py {' '.join(ARGS)}`. {OLD} = runs tagged `{REF_TAG or '(untagged)'}`, "
                 f"{NEW} = runs tagged `{TAG}`; same machine, same binaries and settings.", ""]
    workloads(lines)
    external(lines)
    OUT_MD.write_text("\n".join(lines))
    print(f"wrote {OUT_MD}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
