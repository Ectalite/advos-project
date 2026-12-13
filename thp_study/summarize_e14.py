#!/usr/bin/env python3
"""E14: the promotion thresholds 256/64 (new default) vs 384/256 (old), on E1's synthetic setup and
E6's external set, both measured on the same boot. Also lines E14 up with the original E1 / E6 rows.

Inputs: results/E14_newpol (run_study.py E14), data/E14_summary.csv and data/E6_summary.csv
(summarize_e6.py with E6_EXP=E14_external / E6_external).
Outputs: data/E14_synthetic_verdict.csv, data/E14_external_headline.csv, E14_COMPARISON.md.
Usage: ../.venv-thp/bin/python -B thp_study/summarize_e14.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pandas as pd

STUDY = Path(__file__).resolve().parent
sys.path.insert(0, str(STUDY))
import analyze  # noqa: E402
import verdict  # noqa: E402

DATA = STUDY / "data"


# ---------------------------------------------------------------- synthetic
def synthetic() -> tuple[pd.DataFrame, list[str]]:
    df = analyze.load()
    df = df[(df.status == "ok") & (df.test != "allocation")]
    e1 = df[(df.exp == "E1_sweep") & (df.defrag == "always") & (df.use_zero_page == 0)
            & df.policy.isin(["disabled", "always", "selective"])]
    new = df[(df.exp == "E14_newpol") & (df.config == "t256_64")]
    old_sel = df[(df.exp == "E14_newpol") & (df.config == "t384_256")]
    old = pd.concat([new[new.policy != "selective"], old_sel])   # same-boot always/disabled
    tables = {"E1 (384/256, original run)": verdict.table(e1, ["test", "pattern"]),
              "E14 384/256": verdict.table(old, ["test", "pattern"]),
              "E14 256/64": verdict.table(new, ["test", "pattern"])}
    keep = ["steady sel/always", "end-to-end sel/always", "cold sel/always", "huge saving", "huge MiB sel",
            "steady verdict", "end-to-end within 5 %"]
    wide = None
    for name, t in tables.items():
        t = t.set_index(["test", "pattern"])[keep].add_prefix(f"{name} | ")
        wide = t if wide is None else wide.join(t)
    wide = wide.reset_index()
    wide.to_csv(DATA / "E14_synthetic_verdict.csv", index = False)

    lines = ["## Synthetic (E1 setup: 512 MiB, defrag=always, use_zero_page=0, 5 repetitions)", ""]
    counts = []
    for name, t in tables.items():
        v = t["steady verdict"].str.strip("*").value_counts().to_dict()
        e2e = (t["end-to-end within 5 %"] == "yes").sum()
        counts.append(f"| {name} | {', '.join(f'{k} {n}' for k, n in sorted(v.items()))} | {e2e} of {len(t)} |")
    lines += ["| Run | Steady-state verdicts | End-to-end within 5 % |", "|---|---|---|", *counts, ""]
    lines += ["Ratios are `selective / always` of the medians (< 1: selective faster). "
              "`saving` = 1 - huge(selective) / huge(always). E14 rows share the same `always` runs.", "",
              "| test | pattern | steady E1 | steady 384/256 | steady 256/64 | end-to-end 384/256 | end-to-end 256/64 "
              "| saving 384/256 | saving 256/64 | verdict 384/256 | verdict 256/64 |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
    f2 = lambda v: "n/a" if pd.isna(v) else f"{v:.2f}"
    pc = lambda v: "n/a" if pd.isna(v) else f"{v:.0%}"
    for _, r in wide.iterrows():
        o, n, e = "E14 384/256 | ", "E14 256/64 | ", "E1 (384/256, original run) | "
        lines.append(f"| {r.test} | {r.pattern} | {f2(r.get(e + 'steady sel/always'))} | {f2(r[o + 'steady sel/always'])} "
                     f"| {f2(r[n + 'steady sel/always'])} | {f2(r[o + 'end-to-end sel/always'])} "
                     f"| {f2(r[n + 'end-to-end sel/always'])} | {pc(r[o + 'huge saving'])} | {pc(r[n + 'huge saving'])} "
                     f"| {r[o + 'steady verdict']} | {r[n + 'steady verdict']} |")
    return wide, lines + [""]


# ---------------------------------------------------------------- external
HEADLINE = {
    "gups": ["gups_update_s"],
    "gapbs": ["gapbs_bfs_trial_s", "gapbs_pr_trial_s", "gapbs_cc_trial_s"],
    "redis": ["redis_GET_rps", "redis_SET_rps", "redis_LRANGE_100_rps", "redis_LPUSH_rps"],
    "graphbench": ["graphbench_quotes_epoch_s", "graphbench_algoreas_epoch_s"],
}


def speedup(row) -> float:
    """> 1: faster than clean__never, whatever the metric's direction."""
    r = row["ratio_vs_never"]
    return r if row["better"] == "higher" else 1 / r


def external() -> tuple[pd.DataFrame, list[str]]:
    e14 = pd.read_csv(DATA / "E14_summary.csv").assign(run = "E14")
    e6 = pd.read_csv(DATA / "E6_summary.csv").assign(run = "E6")
    e6 = e6[e6.config.isin(["clean__always", "clean__interpose_selective"])]
    both = pd.concat([e14, e6])
    both = both[both.ratio_vs_never.notna() & (both.ratio_vs_never > 0)]
    both["speedup"] = both.apply(speedup, axis = 1)
    rows = []
    for (run, config), g in both.groupby(["run", "config"]):
        if config == "clean__never":
            continue
        for case in ("gups", "gapbs", "redis", "fleetbench", "graphbench"):
            c = g[g.case == case]
            perf = c[c.metric.str.startswith("fleet::")] if case == "fleetbench" else c[c.metric.isin(HEADLINE[case])]
            huge = c[c.metric == "huge_MiB"]["median"]
            if perf.empty:
                continue
            rows.append({"run": run, "config": config, "case": case, "metrics": len(perf),
                         "speedup_geomean": math.exp(perf.speedup.map(math.log).mean()),
                         "huge_MiB": huge.iloc[0] if len(huge) else float("nan")})
    t = pd.DataFrame(rows)
    t.to_csv(DATA / "E14_external_headline.csv", index = False)

    label = {("E6", "clean__always"): "always (E6)", ("E6", "clean__interpose_selective"): "selective 384/256 (E6)",
             ("E14", "clean__always"): "always", ("E14", "clean__interpose_selective_t384_256"): "selective 384/256",
             ("E14", "clean__interpose_selective_t256_64"): "selective 256/64"}
    order = list(label.values())
    t["label"] = [label.get((r.run, r.config), r.config) for r in t.itertuples()]
    sp = t.pivot(index = "case", columns = "label", values = "speedup_geomean")[order]
    hu = t.pivot(index = "case", columns = "label", values = "huge_MiB")[order]
    lines = ["## External (E6 setup, clean memory, 3 repetitions)", "",
             "Speedup vs `clean__never` (4 KiB pages) on each case's headline metrics, geometric mean "
             "(> 1: faster). GUPS: update time; GAPBS: BFS / PR / CC trial time; Redis: GET / SET / LRANGE / LPUSH "
             "requests per second; fleetbench: every benchmark's CPU time; GraphSAGE: epoch time. "
             "The E6 columns are the original run on another boot.", "",
             "| case | " + " | ".join(order) + " |", "|---|" + "---|" * len(order)]
    for case, r in sp.iterrows():
        lines.append(f"| {case} | " + " | ".join("n/a" if pd.isna(v) else f"{v:.3f}" for v in r) + " |")
    lines += ["", "Peak huge pages (MiB, median):", "",
              "| case | " + " | ".join(order) + " |", "|---|" + "---|" * len(order)]
    for case, r in hu.iterrows():
        lines.append(f"| {case} | " + " | ".join("n/a" if pd.isna(v) else f"{v:.0f}" for v in r) + " |")
    return t, lines + [""]


def main() -> int:
    _, syn = synthetic()
    _, ext = external()
    text = ["# E14: promotion thresholds 256/64 vs 384/256", "",
            "Generated by [summarize_e14.py](summarize_e14.py) from `results/E14_newpol` and `results/E14_external` "
            "(kernel 6.8, both thresholds on the same boot).", "", *syn, *ext]
    (STUDY / "E14_COMPARISON.md").write_text("\n".join(text))
    print("\n".join(text))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
