"""Report figures for finding 17 (E13 threshold sweep, E13b burst prototype, E13c requeue and reclaim).

Usage: ../.venv-thp/bin/python thp_study/plot_e13.py [--e13c-sweep <sweep run dir>]
Reads thp_study/data/E13*_summary.csv (sweep analyse.py output) and the E13c / E7 reclaim manifests.
Writes thp_study/plots/E13_*.png (and .svg). Figures whose inputs are missing are skipped.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import statistics

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

STUDY = Path(__file__).resolve().parent
DATA = STUDY / "data"
PLOTS = STUDY / "plots"

# Reference palette (light mode): categorical slots 1-3 validate all-pairs; chrome and inks.
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID, AXIS, NEUTRAL = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#b5b5b5"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "text.color": INK, "axes.labelcolor": INK2,
    "axes.edgecolor": AXIS, "axes.linewidth": 0.8, "xtick.color": INK2, "ytick.color": INK2,
    "axes.titlesize": 10, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.6, "axes.axisbelow": True, "legend.frameon": False, "figure.dpi": 100,
    "savefig.dpi": 200, "savefig.bbox": "tight", "savefig.facecolor": "white",
})


def save(figure, name: str) -> None:
    for suffix in (".png", ".svg"):
        figure.savefig(PLOTS / (name + suffix))
    plt.close(figure)
    print(PLOTS / (name + ".png"))


def caveat(figure, text: str, y: float = -0.02) -> None:
    figure.text(0.01, y, text, ha = "left", va = "top", fontsize = 7.5, color = INK2, wrap = True)


def gmean(values) -> float:
    values = np.asarray([v for v in values if v > 0])
    return float(np.exp(np.log(values).mean())) if len(values) else float("nan")


def config_of(frame: pd.DataFrame) -> pd.Series:
    variant = frame["variant"] if "variant" in frame else "base"
    label = frame["density"].astype(str) + "/" + frame["run"].astype(str)
    return np.where(frame["policy"] == "selective", label + np.where(variant == "base", "", " " + pd.Series(variant, index = frame.index).astype(str)), frame["policy"])


# ------------------------------------------------------------------ E13: thresholds
def fig_tradeoff(main: pd.DataFrame) -> None:
    chase = main[main.workload == "chase"].copy()
    chase["config"] = config_of(chase)
    summary = chase.groupby("config").agg(speedup = ("steady_speedup_vs_disabled", gmean),
                                          memory = ("final_rss_kib_median", lambda s: s.sum() / 1024 / 1024))
    figure, axes = plt.subplots(figsize = (6.4, 4.0))
    selective = summary[summary.index.str.contains("/")]
    axes.scatter(selective.memory, selective.speedup, s = 22, color = NEUTRAL, edgecolor = "white", linewidth = 0.6,
                 label = "other selective threshold pairs", zorder = 2)
    axes.axhline(1.0, color = AXIS, linewidth = 1.0, zorder = 1)
    highlight = [("always", "always", BLUE, (6, -12)), ("384/256", "384/256 (old default)", ORANGE, (6, -12)),
                 ("256/64", "256/64 (new default)", AQUA, (6, 4))]
    for key, label, colour, offset in highlight:
        x, y = summary.loc[key, "memory"], summary.loc[key, "speedup"]
        axes.scatter([x], [y], s = 70, color = colour, edgecolor = "white", linewidth = 1.5, zorder = 3)
        axes.annotate(f"{label}  {y:.2f}×", (x, y), xytext = offset, textcoords = "offset points", color = INK, fontsize = 8.5)
    for key, label, offset in (("disabled", "4 KiB pages", (8, -12)), ("1/1", "1/1 (promote on first touch)", (6, -12))):
        x, y = summary.loc[key, "memory"], summary.loc[key, "speedup"]
        axes.scatter([x], [y], s = 36, color = "white", edgecolor = INK2, linewidth = 1.2, zorder = 3)
        axes.annotate(label, (x, y), xytext = offset, textcoords = "offset points", color = INK2, fontsize = 8)
    axes.set_xlabel("Memory used, summed over the 24 cases (GiB)")
    axes.set_ylabel("Steady-state speedup vs 4 KiB (geometric mean)")
    axes.set_title("Chase: speedup and memory for every promotion-threshold pair (density/run)")
    axes.legend(loc = "lower right", bbox_to_anchor = (1.0, 0.18), fontsize = 8)
    caveat(figure, "E13, kernel 6.8, 64 × 2 MiB regions; 6 patterns, partial sizes and both timings = 24 cases, 5 repetitions each. "
                   f"Grey dots: the other {len(selective) - 3} density/run pairs (0 = trigger disabled).")
    save(figure, "E13_threshold_tradeoff_chase")


def fig_patterns(main: pd.DataFrame, khugepaged: pd.DataFrame | None) -> None:
    chase = main[(main.workload == "chase") & (main.timing == "settled")].copy()
    chase["config"] = config_of(chase)
    rows = [("sparse", 4), ("scattered", 64), ("scattered", 128), ("scattered", 256), ("scattered", 384),
            ("contiguous", 64), ("contiguous", 128), ("contiguous", 256), ("contiguous", 384), ("dense", 512), ("random", 512)]
    names = [f"{p} ({n} of 512 pages)" if p in ("scattered", "contiguous", "sparse") else p for p, n in rows]
    series = [("always", "always", BLUE, "o"), ("384/256", "384/256 (old default)", ORANGE, "s"), ("256/64", "256/64 (new default)", AQUA, "D")]
    figure, axes = plt.subplots(figsize = (6.4, 4.6))
    y = np.arange(len(rows))[::-1]
    axes.axvline(1.0, color = AXIS, linewidth = 1.0, zorder = 1)
    for index, (key, label, colour, marker) in enumerate(series):
        values = [chase[(chase.config == key) & (chase.pattern == p) & (chase.pages == n)].steady_speedup_vs_disabled.iloc[0] for p, n in rows]
        axes.scatter(values, y + (1 - index) * 0.22, s = 42, marker = marker, color = colour, edgecolor = "white",
                     linewidth = 0.8, label = label, zorder = 3)
    axes.set_yticks(y, names)
    axes.grid(axis = "y", visible = False)
    axes.set_xlabel("Steady-state speedup vs 4 KiB pages (settled timing)")
    axes.set_title("Chase: speedup by access pattern and policy")
    axes.legend(loc = "lower center", bbox_to_anchor = (0.4, 1.01), fontsize = 8, ncols = 3, handletextpad = 0.3)
    axes.set_title("Chase: speedup by access pattern and policy", pad = 24)
    caveat(figure, "E13, kernel 6.8, medians of 5 repetitions. Below 1.0 = slower than 4 KiB pages. "
                   "Scattered/sparse: touched pages evenly spaced; contiguous: first pages of each region.")
    save(figure, "E13_patterns_chase")


# ------------------------------------------------------------------ E13b: burst prototype
def fig_burst(burst: pd.DataFrame) -> None:
    chase = burst[burst.workload == "chase"].copy()
    variants = [("always", "always"), ("base", "256/64"), ("early50", "+ early 50%"), ("cpu", "+ own CPU"), ("early50_cpu", "+ both")]
    figure, panels = plt.subplots(1, 2, figsize = (7.2, 3.4), sharey = True)
    for axes, (pattern, pages, title) in zip(panels, (("random", 512, "random (dense, random order)"),
                                                     ("random_scattered", 128, "random_scattered 128 (sparse, random order)"))):
        part = chase[(chase.pattern == pattern) & (chase.pages == pages)]
        x = np.arange(len(variants))
        for offset, timing, colour in ((-0.19, "overlap", ORANGE), (0.19, "settled", BLUE)):
            values = []
            for key, _ in variants:
                selector = (part.policy == key) if key == "always" else ((part.policy == "selective") & (part.variant == key))
                values.append(part[selector & (part.timing == timing)].steady_speedup_vs_disabled.iloc[0])
            bars = axes.bar(x + offset, values, width = 0.34, color = colour, label = timing, zorder = 2,
                            edgecolor = "white", linewidth = 1.0)
            for bar, value in zip(bars, values):
                axes.annotate(f"{value:.2f}", (bar.get_x() + bar.get_width() / 2, value), xytext = (0, 2),
                              textcoords = "offset points", ha = "center", fontsize = 7, color = INK)
        axes.axhline(1.0, color = INK2, linewidth = 0.8, linestyle = (0, (3, 2)), zorder = 3)
        axes.set_xticks(x, [label for _, label in variants], rotation = 20, ha = "right")
        axes.grid(axis = "x", visible = False)
        axes.set_title(title, fontsize = 9)
    panels[0].set_ylabel("Steady-state speedup vs 4 KiB")
    panels[0].set_ylim(0, 1.6)
    figure.legend(*panels[0].get_legend_handles_labels(), loc = "upper right", bbox_to_anchor = (0.99, 1.0), ncols = 2,
                  fontsize = 8, title = "timing", title_fontsize = 8)
    figure.suptitle("Chase: burst-aware promotion variants (thresholds 256/64)", x = 0.01, ha = "left", fontweight = "bold", fontsize = 10)
    caveat(figure, "E13b, kernel 6.8, medians of 5 repetitions. overlap: measured while promotions run; settled: after they finish. "
                   "Early 50% halves the density threshold for interleaved fills; own CPU = promotion thread on CPU 4 "
                   "(without requeue). Dashed line: 4 KiB pages.")
    figure.tight_layout()
    save(figure, "E13b_burst_variants_chase")


# ------------------------------------------------------------------ E13c: requeue
def fig_requeue(sweep: pd.DataFrame) -> None:
    chase = sweep[(sweep.workload == "chase") & (sweep.policy == "selective") & (sweep.timing == "settled")]
    rows = [("dense", 512, "dense"), ("contiguous", 128, "contig.\n128"), ("contiguous", 256, "contig.\n256"),
            ("contiguous", 384, "contig.\n384"), ("random", 512, "random")]
    series = [("base", "same CPU", BLUE), ("norequeue_cpu", "own CPU, no requeue", ORANGE), ("cpu", "own CPU + requeue", AQUA)]
    figure, panels = plt.subplots(1, 2, figsize = (9.2, 3.6))
    x = np.arange(len(rows))
    for axes, column, scale, ylabel, fmt in ((panels[0], "final_huge_fraction_median", 100, "Memory in huge pages (%)", "{:.0f}"),
                                             (panels[1], "steady_speedup_vs_disabled", 1, "Steady-state speedup vs 4 KiB", "{:.2f}")):
        for index, (key, label, colour) in enumerate(series):
            values = [chase[(chase.variant == key) & (chase.pattern == p) & (chase.pages == n)][column].iloc[0] * scale for p, n, _ in rows]
            bars = axes.bar(x + (index - 1) * 0.26, values, width = 0.24, color = colour, label = label, zorder = 2,
                            edgecolor = "white", linewidth = 1.0)
            for bar, value in zip(bars, values):
                if scale == 100 and value >= 99.5:
                    continue   # full coverage needs no label; the axis shows 100
                axes.annotate(fmt.format(value), (bar.get_x() + bar.get_width() / 2, value), xytext = (0, 2),
                              textcoords = "offset points", ha = "center", fontsize = 6.5, color = INK)
        axes.set_xticks(x, [name for _, _, name in rows])
        axes.grid(axis = "x", visible = False)
        axes.set_ylabel(ylabel)
    panels[1].axhline(1.0, color = INK2, linewidth = 0.8, linestyle = (0, (3, 2)), zorder = 3)
    panels[0].set_ylim(0, 110)
    panels[1].set_ylim(0, 1.55)
    figure.legend(*panels[0].get_legend_handles_labels(), loc = "upper center", bbox_to_anchor = (0.5, 0.0), ncols = 3, fontsize = 8)
    figure.suptitle("Chase: promotion thread on its own CPU, with and without EAGAIN requeue (256/64, settled)",
                    x = 0.01, ha = "left", fontweight = "bold", fontsize = 10)
    caveat(figure, y = -0.13, text = "E13c, kernel 6.8, medians of 5 repetitions. Without requeue, MADV_COLLAPSE fails with EAGAIN while the "
                   "workload keeps populating; requeue retries up to 8 times with 1–64 ms backoff. Dashed line: 4 KiB pages.")
    figure.tight_layout()
    save(figure, "E13c_requeue_chase")


# ------------------------------------------------------------------ E13c: reclaim shrink rule
def reclaim_medians(directory: Path) -> dict:
    manifests = sorted(directory.glob("*/manifest.json"))
    if not manifests:
        return {}
    values = {}
    for sample in json.loads(manifests[-1].read_text())["samples"]:
        m = sample.get("measurements")
        if sample.get("status") != "ok" or not isinstance(m, dict):
            continue
        entry = values.setdefault((sample["test"], sample["pattern"], sample["policy"]), {"rss": [], "ns": []})
        entry["rss"].append(m["arena_rss_kib"] / 1024)
        entry["ns"].append(m["steady_ns"] / m["operations"])
    return {key: {name: statistics.median(v) for name, v in entry.items()} for key, entry in values.items()}


def fig_reclaim() -> bool:
    runs = [("selective (no reclaim)", None, INK2),
            ("reclaim, old rule (E7, 384/256)", STUDY / "results/E7_reclaim/main", BLUE),
            ("reclaim, new rule, 384/256", STUDY / "results/E13c_reclaim/reclaim_new_rule_t384_256", ORANGE),
            ("reclaim, new rule, 256/64", STUDY / "results/E13c_reclaim/reclaim_new_rule_t256_64", AQUA)]
    data = {label: reclaim_medians(path) for label, path, _ in runs if path is not None}
    if not all(data.values()):
        print("reclaim figure skipped: E13c reclaim runs missing")
        return False
    old = data[runs[1][0]]
    patterns = ["partial", "phase", "dense", "random", "sparse"]
    figure, panels = plt.subplots(1, 2, figsize = (7.6, 3.4))
    x = np.arange(len(patterns))
    for axes, column, ylabel in ((panels[0], "rss", "Arena RSS (MiB)"), (panels[1], "ns", "Steady state (ns/op)")):
        for index, (label, path, colour) in enumerate(runs):
            if path is None:
                values = [old[("chase", p, "selective")][column] for p in patterns]
            else:
                values = [data[label][("chase", p, "selective_reclaim")][column] for p in patterns]
            bars = axes.bar(x + (index - 1.5) * 0.2, values, width = 0.19, color = colour, label = label, zorder = 2,
                            edgecolor = "white", linewidth = 0.8, hatch = "////" if path is None else None)
            if column == "rss":
                for bar, value in zip(bars, values):
                    if value < 20:   # near-zero bars are invisible; print their value
                        axes.annotate(f"{value:.0f}", (bar.get_x() + bar.get_width() / 2, value), xytext = (0, 2),
                                      textcoords = "offset points", ha = "center", fontsize = 6.5, color = INK)
        axes.set_xticks(x, patterns)
        axes.grid(axis = "x", visible = False)
        axes.set_ylabel(ylabel)
    figure.legend(*panels[0].get_legend_handles_labels(), loc = "upper center", bbox_to_anchor = (0.5, 0.0), ncols = 2, fontsize = 8)
    figure.suptitle("Chase: selective_reclaim before and after the shrink-rule fix", x = 0.01, ha = "left", fontweight = "bold", fontsize = 10)
    caveat(figure, y = -0.17, text = "E7 (kernel 6.8.0-149) and E13c (6.8.0-155), 512 MiB, medians of 5 repetitions, 2 s steady phase. "
                   "New rule: shrink only regions that no longer qualify for promotion. Hatched: selective without reclaim (E7).")
    figure.tight_layout()
    save(figure, "E13c_reclaim_rule_chase")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description = __doc__)
    parser.add_argument("--e13c-sweep", type = Path, help = "E13c sweep run directory (default: data/E13c_requeue_sweep_summary.csv)")
    args = parser.parse_args()
    PLOTS.mkdir(exist_ok = True)
    main_csv = DATA / "E13_promo_sweep_summary.csv"
    kh_csv = DATA / "E13_promo_sweep_khugepaged_summary.csv"
    if main_csv.exists():
        main_frame = pd.read_csv(main_csv)
        fig_tradeoff(main_frame)
        fig_patterns(main_frame, pd.read_csv(kh_csv) if kh_csv.exists() else None)
    if (DATA / "E13b_burst_prototype_summary.csv").exists():
        fig_burst(pd.read_csv(DATA / "E13b_burst_prototype_summary.csv"))
    requeue_csv = args.e13c_sweep / "summary.csv" if args.e13c_sweep else DATA / "E13c_requeue_sweep_summary.csv"
    if requeue_csv.exists():
        fig_requeue(pd.read_csv(requeue_csv))
    else:
        print(f"requeue figure skipped: {requeue_csv} missing")
    fig_reclaim()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
