"""E13c summary: EAGAIN requeue (sweep run) and the selective_reclaim shrink-rule fix (run_study E13c).

Usage: summarize_e13c.py --sweep-run <promo_threshold_sweep/results/<run>> [--out thp_study/E13c_SUMMARY.md]
Reads the sweep's summary.csv (run analyse.py first) and the E13c / E7 manifests under thp_study/results.
Missing inputs are reported in the output instead of failing, so a partial pipeline still gets a summary.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import statistics

STUDY = Path(__file__).resolve().parent
RESULTS = STUDY / "results"
VARIANTS = ("base", "norequeue", "cpu", "norequeue_cpu")
RECLAIM_RUNS = (("E7 old rule, 384/256", RESULTS / "E7_reclaim/main"),
                ("new rule, 384/256", RESULTS / "E13c_reclaim/reclaim_new_rule_t384_256"),
                ("new rule, 256/64", RESULTS / "E13c_reclaim/reclaim_new_rule_t256_64"))


def fmt(value, digits = 2) -> str:
    return "–" if value is None or (isinstance(value, float) and math.isnan(value)) else f"{value:.{digits}f}"


def requeue_section(run: Path | None) -> list[str]:
    import pandas as pd
    lines = ["## EAGAIN requeue (sweep, 256/64)", ""]
    if run is None or not (run / "summary.csv").exists():
        return lines + [f"No sweep summary found ({run}); run `scripts/analyse.py --run-dir` on the sweep run.", ""]
    frame = pd.read_csv(run / "summary.csv")
    manifest = json.loads((run / "manifest.json").read_text())
    lines += [f"Run `{run.name}`: complete={manifest.get('complete')}, all_samples_passed={manifest.get('all_samples_passed')}, "
              f"restored={manifest.get('restored')}. Speedup = steady time of `disabled` / policy (medians). "
              "Variants: `base` = requeue on (handler default), `norequeue` = old behaviour, `cpu` = promotion "
              "thread on its own CPU.", ""]
    frame["config"] = frame.apply(lambda row: row["variant"] if row["policy"] == "selective" else row["policy"], axis = 1)
    for workload in ("chase", "matrix"):
        part = frame[frame.workload == workload]
        if part.empty:
            continue
        lines += [f"### {workload}", "",
                  "| pattern | pages | timing | always | " + " | ".join(VARIANTS) + " | huge fraction (" + " / ".join(VARIANTS) + ") | failed regions (" + " / ".join(VARIANTS) + ") | requeues (" + " / ".join(VARIANTS) + ") |",
                  "|---|---|---|---|" + "---|" * len(VARIANTS) + "---|---|---|"]
        for (pattern, pages, timing), group in part.groupby(["pattern", "pages", "timing"]):
            by = {row["config"]: row for _, row in group.iterrows()}
            get = lambda name, column: by[name][column] if name in by and column in by[name] else None
            lines.append(f"| {pattern} | {pages} | {timing} | {fmt(get('always', 'steady_speedup_vs_disabled'))} | "
                         + " | ".join(fmt(get(v, "steady_speedup_vs_disabled")) for v in VARIANTS) + " | "
                         + " / ".join(fmt(get(v, "final_huge_fraction_median")) for v in VARIANTS) + " | "
                         + " / ".join(fmt(get(v, "failed_regions_median"), 0) for v in VARIANTS) + " | "
                         + " / ".join(fmt(get(v, "requeued_collapses_median"), 0) for v in VARIANTS) + " |")
        lines.append("")
        means = []
        for name in ("always", *VARIANTS):
            values = part[part.config == name]["steady_speedup_vs_disabled"].dropna()
            values = values[values > 0]
            means.append(f"{name} {math.exp(sum(map(math.log, values)) / len(values)):.3f}" if len(values) else f"{name} –")
        lines += [f"Geometric mean speedup over all {workload} cases: " + ", ".join(means) + ".", ""]
    return lines


def reclaim_samples(directory: Path) -> list[dict]:
    manifests = sorted(directory.glob("*/manifest.json"))
    if not manifests:
        return []
    return [sample for sample in json.loads(manifests[-1].read_text())["samples"]
            if sample.get("status") == "ok" and isinstance(sample.get("measurements"), dict)]


def reclaim_section() -> list[str]:
    lines = ["## selective_reclaim shrink rule", "",
             "Old rule (E7): shrink a promoted region once ≥ 256 subpages are all zero. New rule: also require that the "
             "region no longer qualifies for promotion (non-zero subpages < density threshold and longest non-zero run "
             "< run threshold). Medians over repetitions; RSS and huge pages are for the arena only. E7 ran on "
             "6.8.0-149, E13c on 6.8.0-155.", ""]
    data = {label: reclaim_samples(path) for label, path in RECLAIM_RUNS}
    missing = [label for label, samples in data.items() if not samples]
    if missing:
        lines += ["Missing runs: " + ", ".join(missing) + ".", ""]
    table = {}
    for label, samples in data.items():
        for sample in samples:
            m = sample["measurements"]
            key = (sample["test"], sample["pattern"], sample["policy"])
            entry = table.setdefault(key, {}).setdefault(label, {"rss": [], "huge": [], "ns": [], "shrunk": [], "thr": set()})
            entry["rss"].append(m["arena_rss_kib"] / 1024)
            entry["huge"].append(m["arena_anon_huge_kib"] / 1024)
            entry["ns"].append(m["steady_ns"] / m["operations"])
            entry["shrunk"].append(m.get("shrunk_regions", 0))
            entry["thr"].add((m.get("density_threshold_pages"), m.get("run_threshold_pages")))
    labels = [label for label, _ in RECLAIM_RUNS]
    lines += ["| workload | pattern | policy | " + " | ".join(f"{label}: RSS / huge MiB, ns/op, shrunk" for label in labels) + " |",
              "|---|---|---|" + "---|" * len(labels)]
    for (test, pattern, policy) in sorted(table):
        cells = []
        for label in labels:
            entry = table[(test, pattern, policy)].get(label)
            if entry is None:
                cells.append("–")
                continue
            med = lambda values: statistics.median(values)
            cells.append(f"{med(entry['rss']):.0f} / {med(entry['huge']):.0f}, {med(entry['ns']):.1f}, {med(entry['shrunk']):.0f}")
        lines.append(f"| {test} | {pattern} | {policy} | " + " | ".join(cells) + " |")
    thresholds = {label: sorted({t for e in table.values() if label in e for t in e[label]["thr"]}) for label in labels}
    lines += ["", "Thresholds recorded in the samples: " + "; ".join(f"{label}: {value}" for label, value in thresholds.items()) + ".", ""]
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description = __doc__)
    parser.add_argument("--sweep-run", type = Path)
    parser.add_argument("--out", type = Path, default = STUDY / "E13c_SUMMARY.md")
    args = parser.parse_args()
    lines = ["# E13c — EAGAIN requeue and reclaim shrink rule", "",
             "Generated by `thp_study/summarize_e13c.py` (pipeline `thp_study/pipeline_e13c.sh`).", ""]
    lines += requeue_section(args.sweep_run.resolve() if args.sweep_run else None)
    lines += reclaim_section()
    args.out.write_text("\n".join(lines) + "\n")
    print(args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
