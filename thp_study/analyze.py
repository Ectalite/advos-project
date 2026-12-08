#!/usr/bin/env python3
"""
Collect every sample of the THP study into thp_study/data/samples.csv,
write aggregate tables (thp_study/data/*.csv) and plots (thp_study/plots/*.png).

Run with the plotting venv:  ../.venv-thp/bin/python thp_study/analyze.py
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

STUDY = Path(__file__).resolve().parent
RESULTS = STUDY / "results"
DATA = STUDY / "data"
PLOTS = STUDY / "plots"

# Reference palette, categorical slots 1-4 (fixed order: policy identity, never rank).
POLICIES = ["disabled", "always", "khugepaged", "selective"]
POLICY_COLOR = {"disabled": "#257de0", "always": "#f47230", "khugepaged": "#00b894", "selective": "#f2a600",
                "selective_reclaim": "#ee7fac"}
PATTERNS = ["dense", "sparse", "random", "phase"]
DEFRAGS = ["always", "defer", "defer+madvise", "madvise", "never"]
TESTS = ["matrix", "chase", "hash"]
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({
    "figure.dpi": 130, "savefig.dpi": 130, "savefig.bbox": "tight", "font.size": 9,
    "axes.edgecolor": INK2, "axes.labelcolor": INK, "axes.titlecolor": INK, "axes.titlesize": 10,
    "xtick.color": INK2, "ytick.color": INK2, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.6, "axes.axisbelow": True, "axes.spines.top": False,
    "axes.spines.right": False, "legend.frameon": False,
})


# ------------------------------------------------------------------ loading
def load() -> pd.DataFrame:
    rows = []
    for done in sorted(RESULTS.glob("*/*/DONE.json")):
        meta = json.loads(done.read_text())
        for manifest_path in sorted(done.parent.glob("*/manifest.json")):
            manifest = json.loads(manifest_path.read_text())
            regions = manifest["arguments"]["regions"]
            for s in manifest["samples"]:
                if s.get("status") != "ok":
                    rows.append({"exp": meta["exp"], "config": meta["name"], "test": s["test"],
                                 "policy": s["policy"], "pattern": s["pattern"], "status": s["status"]})
                    continue
                m = s["measurements"]
                perf = {c["event"]: c.get("scaled") for c in m.get("perf", [])}
                rows.append({
                    "exp": meta["exp"], "config": meta["name"], "status": "ok",
                    "test": s["test"], "policy": s["policy"], "pattern": s["pattern"],
                    "defrag": s["defrag_scheme"], "use_zero_page": s["use_zero_page"],
                    "allocator": s["allocator"], "rep": s["repetition"], "regions": regions,
                    "wait_ms": manifest["arguments"]["wait_ms"],
                    "cold_ns": m["cold_ns"], "steady_ns": m["steady_ns"], "total_ns": m["total_ns"],
                    "active_total_ns": m["active_total_ns"], "operations": m.get("operations"),
                    "populated_pages": m.get("populated_pages"), "rss_kib": m["rss_kib"],
                    "anon_huge_kib": m["anon_huge_kib"], "cold_anon_huge_kib": m.get("cold_anon_huge_kib"),
                    "arena_anon_huge_kib": m.get("arena_anon_huge_kib"), "collapse_ns": m.get("collapse_ns", 0),
                    "minor_faults": m.get("minor_faults"),
                    "dtlb_loads": perf.get("dTLB-loads"), "dtlb_misses": perf.get("dTLB-load-misses"),
                    "swap_kib": m.get("swap_kib", 0), "sampling_faults": m.get("sampling_faults", 0),
                    "shrunk_pages": m.get("shrunk_pages", 0), "demoted_regions": m.get("demoted_regions", 0),
                    "repromoted_regions": m.get("repromoted_regions", 0), "reclaim_ns": m.get("reclaim_ns", 0),
                    "reclaim_epochs": m.get("reclaim_epochs", 0), "promoted_regions": m.get("promoted_regions", 0),
                    "knobs": json.dumps({Path(k).name if "hugepages-" not in k else Path(k).parent.name: v
                                         for k, v in meta["knobs"].items()}),
                })
    df = pd.DataFrame(rows)
    ok = df["status"] == "ok"
    df.loc[ok, "steady_ns_per_op"] = df.loc[ok, "steady_ns"] / df.loc[ok, "operations"].replace(0, np.nan)
    df.loc[ok, "cold_ns_per_page"] = df.loc[ok, "cold_ns"] / df.loc[ok, "populated_pages"].replace(0, np.nan)
    df.loc[ok, "dtlb_miss_rate"] = df.loc[ok, "dtlb_misses"] / df.loc[ok, "dtlb_loads"]
    return df


def med_err(values: pd.Series) -> tuple[float, float, float]:
    """median with min/max whiskers across passes"""
    v = values.dropna()
    if v.empty:
        return np.nan, 0.0, 0.0
    med = v.median()
    return med, med - v.min(), v.max() - med


def save(fig, name: str) -> None:
    fig.savefig(PLOTS / name)
    plt.close(fig)
    print("wrote", PLOTS / name)


def policy_legend(fig, policies, y: float = 1.13) -> None:
    handles = [plt.Rectangle((0, 0), 1, 1, color = POLICY_COLOR[p]) for p in policies]
    fig.legend(handles, policies, loc = "upper center", ncol = len(policies),
               bbox_to_anchor = (0.5, y), title = "THP policy", title_fontsize = 9)


def grouped_bars(ax, sub: pd.DataFrame, metric: str, groups: list[str], group_col: str,
                 policies: list[str], scale: float = 1.0) -> None:
    width = 0.8 / len(policies)
    x = np.arange(len(groups))
    for i, policy in enumerate(policies):
        stats = [med_err(sub[(sub[group_col] == g) & (sub.policy == policy)][metric] / scale) for g in groups]
        med = [s[0] for s in stats]
        err = np.array([[s[1] for s in stats], [s[2] for s in stats]])
        ax.bar(x + (i - (len(policies) - 1) / 2) * width, med, width * 0.92, yerr = err,
               color = POLICY_COLOR[policy], error_kw = {"elinewidth": 0.8, "capsize": 1.5, "ecolor": INK2})
    ax.set_xticks(x, groups)


def heatmaps(grids: dict, rows: list[str], cols: list[str], title: str, fname: str, min_span: float = 1.25) -> None:
    """diverging blue<->red around 1.0 on a log scale shared by all panels"""
    from matplotlib.colors import LogNorm
    values = np.concatenate([g[np.isfinite(g)].ravel() for g in grids.values()])
    span = max(min_span, float(np.exp(np.max(np.abs(np.log(values))))))
    norm = LogNorm(vmin = 1 / span, vmax = span)
    fig, axes = plt.subplots(1, len(grids), figsize = (4.0 * len(grids) + 1.2, 3.2), squeeze = False)
    for ax, (test, grid) in zip(axes[0], grids.items()):
        im = ax.imshow(grid, cmap = "RdBu_r", norm = norm, aspect = "auto")
        for i in range(grid.shape[0]):
            for k in range(grid.shape[1]):
                v = grid[i, k]
                dark = abs(np.log(v)) > 0.6 * np.log(span)
                ax.text(k, i, f"{v:.2f}", ha = "center", va = "center", fontsize = 8, color = "white" if dark else INK)
        ax.set_xticks(range(len(cols)), cols, rotation = 30, ha = "right")
        ax.set_yticks(range(len(rows)), rows if ax is axes[0][0] else [])
        ax.grid(False)
        ax.set_title(test)
    fig.subplots_adjust(right = 0.9, wspace = 0.08)
    cax = fig.add_axes([0.92, 0.2, 0.012, 0.65])
    from matplotlib.ticker import FixedLocator, NullLocator, FuncFormatter
    cbar = fig.colorbar(im, cax = cax, label = "ratio (log scale)")
    ticks = [t for t in (0.05, 0.1, 0.25, 0.5, 0.8, 0.9, 1.0, 1.1, 1.25, 2, 4, 10, 20) if 1 / span <= t <= span]
    cbar.ax.yaxis.set_major_locator(FixedLocator(ticks))
    cbar.ax.yaxis.set_minor_locator(NullLocator())
    cbar.ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    fig.suptitle(title, y = 1.06, fontsize = 9)
    save(fig, fname)


# ------------------------------------------------------------------ E1
def e1(df: pd.DataFrame) -> None:
    d = df[(df.exp == "E1_sweep") & (df.status == "ok")]
    if d.empty:
        return
    base = d[(d.defrag == "always") & (d.use_zero_page == 0)]
    tests = [t for t in TESTS if t in set(d.test)]

    for metric, label, scale, fname in [
        ("steady_ns_per_op", "steady-state time per operation (ns)", 1, "E1_steady_per_op_by_policy.png"),
        ("cold_ns_per_page", "population time per 4 KiB page (ns)\n(page faults + first touch)", 1, "E1_cold_per_page_by_policy.png"),
        ("active_total_ns", "end-to-end runtime (ms)", 1e6, "E1_total_by_policy.png"),
    ]:
        fig, axes = plt.subplots(1, len(tests), figsize = (4.2 * len(tests), 3.4), squeeze = False)
        for ax, test in zip(axes[0], tests):
            sub = base[base.test == test]
            grouped_bars(ax, sub, metric, PATTERNS, "pattern", POLICIES, scale)
            ax.set_title(test)
            ax.set_ylabel(label if ax is axes[0][0] else "")
            if metric == "cold_ns_per_page":
                ax.set_yscale("log")
        policy_legend(fig, POLICIES)
        fig.suptitle(f"E1 · host defrag=always, use_zero_page=0 · median of 5 passes, whiskers min–max", y = -0.02, fontsize = 8, color = INK2)
        save(fig, fname)

    # dTLB miss rate
    if base.dtlb_miss_rate.notna().any():
        fig, axes = plt.subplots(1, len(tests), figsize = (4.2 * len(tests), 3.4), squeeze = False)
        for ax, test in zip(axes[0], tests):
            grouped_bars(ax, base[base.test == test], "dtlb_miss_rate", PATTERNS, "pattern", POLICIES, 0.01)
            ax.set_title(test)
            ax.set_ylabel("dTLB load-miss rate (%)" if ax is axes[0][0] else "")
        policy_legend(fig, POLICIES)
        fig.suptitle("E1 · user-space dTLB read misses / dTLB reads during the steady phase", y = -0.02, fontsize = 8, color = INK2)
        save(fig, "E1_dtlb_miss_rate.png")

    # memory footprint: RSS and huge-page backed memory
    fig, axes = plt.subplots(2, len(tests), figsize = (4.2 * len(tests), 5.8), squeeze = False, sharex = True)
    for j, test in enumerate(tests):
        sub = base[base.test == test]
        grouped_bars(axes[0][j], sub, "rss_kib", PATTERNS, "pattern", POLICIES, 1024)
        grouped_bars(axes[1][j], sub, "anon_huge_kib", PATTERNS, "pattern", POLICIES, 1024)
        axes[0][j].set_title(test)
    axes[0][0].set_ylabel("process RSS (MiB)")
    axes[1][0].set_ylabel("AnonHugePages (MiB)")
    policy_legend(fig, POLICIES)
    save(fig, "E1_memory_footprint.png")

    # defrag heatmaps: sum over patterns of median runtime, relative to defrag=always (runtime-weighted)
    table = []
    grids = {}
    for test in tests:
        sub = d[(d.test == test) & (d.use_zero_page == 0)]
        med = sub.groupby(["policy", "pattern", "defrag"]).active_total_ns.median()
        grid = np.full((len(POLICIES), len(DEFRAGS)), np.nan)
        for i, policy in enumerate(POLICIES):
            ref = sum(med.get((policy, pt, "always"), np.nan) for pt in PATTERNS)
            for k, defrag in enumerate(DEFRAGS):
                grid[i, k] = sum(med.get((policy, pt, defrag), np.nan) for pt in PATTERNS) / ref
                table.append({"test": test, "policy": policy, "defrag": DEFRAGS[k], "runtime_ratio_vs_defrag_always": grid[i, k]})
        grids[test] = grid
    heatmaps(grids, POLICIES, DEFRAGS, "E1 · runtime with each host defrag mode ÷ runtime with defrag=always\n"
             "(sum of per-pattern medians, use_zero_page=0; 1.00 = no effect)", "E1_defrag_effect_heatmap.png")
    pd.DataFrame(table).to_csv(DATA / "E1_defrag_ratios.csv", index = False)

    # use_zero_page heatmaps: per policy x pattern, median over defrag modes of (zp=1 / zp=0)
    grids = {}
    rows = []
    for test in tests:
        sub = d[d.test == test]
        med = sub.groupby(["policy", "pattern", "defrag", "use_zero_page"]).active_total_ns.median()
        grid = np.full((len(POLICIES), len(PATTERNS)), np.nan)
        for i, policy in enumerate(POLICIES):
            for j, pattern in enumerate(PATTERNS):
                r = [med.get((policy, pattern, df_, 1), np.nan) / med.get((policy, pattern, df_, 0), np.nan) for df_ in DEFRAGS]
                grid[i, j] = float(np.nanmedian(r))
                rows.append({"test": test, "policy": policy, "pattern": pattern, "runtime_ratio_zp1_over_zp0": grid[i, j]})
        grids[test] = grid
    heatmaps(grids, POLICIES, PATTERNS, "E1 · runtime with use_zero_page=1 ÷ runtime with use_zero_page=0\n"
             "(median over the 5 defrag modes; <1 = huge zero page helps, >1 = hurts)", "E1_zero_page_effect.png")
    pd.DataFrame(rows).to_csv(DATA / "E1_zero_page_ratios.csv", index = False)

    # pass-to-pass variability
    cv = (d.groupby(["test", "policy", "pattern", "defrag", "use_zero_page"]).active_total_ns
          .agg(lambda v: v.std() / v.mean() * 100).rename("cv_percent").reset_index())
    cv.to_csv(DATA / "E1_pass_variability.csv", index = False)
    fig, ax = plt.subplots(figsize = (6.5, 3.2))
    data = [cv[(cv.test == t) & (cv.policy == p)].cv_percent.dropna() for t in tests for p in POLICIES]
    pos = [i * 5 + j for i in range(len(tests)) for j in range(len(POLICIES))]
    bp = ax.boxplot(data, positions = pos, widths = 0.75, patch_artist = True, showfliers = True,
                    flierprops = {"markersize": 3, "markeredgecolor": INK2})
    for patch, (t, p) in zip(bp["boxes"], [(t, p) for t in tests for p in POLICIES]):
        patch.set_facecolor(POLICY_COLOR[p]); patch.set_edgecolor(INK2)
    for med in bp["medians"]:
        med.set_color(INK)
    ax.set_xticks([i * 5 + 1.5 for i in range(len(tests))], tests)
    ax.set_ylabel("coefficient of variation across 5 passes (%)")
    ax.set_title("E1 · pass-to-pass noise of end-to-end runtime (one point per configuration)")
    handles = [plt.Rectangle((0, 0), 1, 1, color = POLICY_COLOR[p]) for p in POLICIES]
    ax.legend(handles, POLICIES, ncol = 4, loc = "upper center", bbox_to_anchor = (0.5, -0.1))
    save(fig, "E1_pass_variability.png")

    # allocation workload (malloc/free; container policy only sets host THP mode)
    a = d[d.test == "allocation"]
    if not a.empty:
        fig, ax = plt.subplots(figsize = (6.5, 3.2))
        sub = a[a.use_zero_page == 0]
        grouped_bars(ax, sub, "active_total_ns", DEFRAGS, "defrag", ["disabled", "always"], 1e6)
        ax.set_ylabel("runtime (ms)")
        ax.set_xlabel("host defrag mode")
        ax.set_title("E1 · allocation (glibc malloc/free churn) · median of 5 passes")
        handles = [plt.Rectangle((0, 0), 1, 1, color = POLICY_COLOR[p]) for p in ["disabled", "always"]]
        ax.legend(handles, ["disabled", "always"], ncol = 2)
        save(fig, "E1_allocation.png")

    # aggregate table
    agg = (d.groupby(["test", "policy", "pattern", "defrag", "use_zero_page"])
           .agg(passes = ("active_total_ns", "size"), total_ms_median = ("active_total_ns", lambda v: v.median() / 1e6),
                cold_ms_median = ("cold_ns", lambda v: v.median() / 1e6), steady_ms_median = ("steady_ns", lambda v: v.median() / 1e6),
                rss_mib = ("rss_kib", lambda v: v.median() / 1024), huge_mib = ("anon_huge_kib", lambda v: v.median() / 1024),
                dtlb_miss_rate = ("dtlb_miss_rate", "median")).reset_index())
    agg.to_csv(DATA / "E1_summary.csv", index = False)


# ------------------------------------------------------------------ E2
def e2(df: pd.DataFrame) -> None:
    d = df[(df.exp == "E2_scaling") & (df.status == "ok")]
    if d.empty:
        return
    d = d.assign(ws_mib = d.regions * 2)
    policies = [p for p in POLICIES if p in set(d.policy)]
    sizes = sorted(d.ws_mib.unique())
    for metric, label, fname in [("steady_ns_per_op", "steady time per op (ns)", "E2_scaling_steady.png"),
                                 ("cold_ns_per_page", "population time per 4 KiB page (ns)", "E2_scaling_cold.png")]:
        fig, axes = plt.subplots(2, 3, figsize = (12, 6), squeeze = False)
        for i, pattern in enumerate(["dense", "random"]):
            for j, test in enumerate(TESTS):
                ax = axes[i][j]
                for policy in policies:
                    stats = [med_err(d[(d.test == test) & (d.pattern == pattern) & (d.policy == policy) & (d.ws_mib == s)][metric]) for s in sizes]
                    ax.errorbar(sizes, [s[0] for s in stats], yerr = np.array([[s[1] for s in stats], [s[2] for s in stats]]),
                                color = POLICY_COLOR[policy], lw = 2, marker = "o", ms = 5, capsize = 2, label = policy)
                ax.set_xscale("log", base = 2)
                ax.set_xticks(sizes, [f"{s} MiB" if s < 1024 else f"{s // 1024} GiB" for s in sizes])
                ax.set_title(f"{test} · {pattern}")
                if j == 0:
                    ax.set_ylabel(label)
        axes[0][0].legend()
        fig.suptitle("E2 · working-set scaling (defrag=always, use_zero_page=0) · median of 5 passes", y = 1.0)
        fig.tight_layout()
        save(fig, fname)
    (d.groupby(["test", "pattern", "policy", "ws_mib"])
     .agg(steady_ns_per_op = ("steady_ns_per_op", "median"), cold_ns_per_page = ("cold_ns_per_page", "median"),
          dtlb_miss_rate = ("dtlb_miss_rate", "median"), huge_mib = ("anon_huge_kib", lambda v: v.median() / 1024))
     .reset_index().to_csv(DATA / "E2_summary.csv", index = False))


# ------------------------------------------------------------------ E3
E3_ORDER = ["default_sleep10000_scan4096", "sleep1000_scan4096", "sleep100_scan4096", "sleep100_scan65536",
            "fast_maxptesnone256", "fast_maxptesnone64", "fast_maxptesnone0", "fast_khdefrag0"]
E3_LABEL = {"default_sleep10000_scan4096": "default\n10s/4096", "sleep1000_scan4096": "1s/4096",
            "sleep100_scan4096": "100ms/4096", "sleep100_scan65536": "fast\n100ms/65536",
            "fast_maxptesnone256": "fast\nptes_none\n256", "fast_maxptesnone64": "fast\nptes_none\n64",
            "fast_maxptesnone0": "fast\nptes_none\n0", "fast_khdefrag0": "fast\nkh_defrag\n0"}


def e3(df: pd.DataFrame) -> None:
    d = df[(df.exp == "E3_khugepaged") & (df.status == "ok")]
    if d.empty:
        return
    configs = [c for c in E3_ORDER if c in set(d.config)]
    patterns = ["dense", "sparse", "phase"]
    pattern_color = {"dense": "#257de0", "sparse": "#f47230", "phase": "#00b894"}
    fig, axes = plt.subplots(3, 2, figsize = (13, 9), squeeze = False, sharex = True)
    for j, test in enumerate(["matrix", "chase"]):
        sub = d[(d.test == test) & (d.policy == "khugepaged")]
        for i, (metric, label, scale) in enumerate([("anon_huge_kib", "AnonHugePages after 3 s wait (MiB)", 1024),
                                                    ("rss_kib", "process RSS (MiB)", 1024),
                                                    ("steady_ns_per_op", "steady time per op (ns)", 1)]):
            ax = axes[i][j]
            width = 0.8 / len(patterns)
            for k, pattern in enumerate(patterns):
                stats = [med_err(sub[(sub.config == c) & (sub.pattern == pattern)][metric] / scale) for c in configs]
                x = np.arange(len(configs)) + (k - 1) * width
                ax.bar(x, [s[0] for s in stats], width * 0.92, color = pattern_color[pattern], label = pattern,
                       yerr = np.array([[s[1] for s in stats], [s[2] for s in stats]]),
                       error_kw = {"elinewidth": 0.8, "capsize": 1.5, "ecolor": INK2})
            # reference line: disabled policy (4 KiB pages), pooled over configs
            if metric == "steady_ns_per_op":
                for k, pattern in enumerate(patterns):
                    ref = d[(d.test == test) & (d.policy == "disabled") & (d.pattern == pattern)][metric].median()
                    ax.axhline(ref, color = pattern_color[pattern], lw = 1, ls = "--")
            if j == 0:
                ax.set_ylabel(label)
            if i == 0:
                ax.set_title(f"{test} · policy=khugepaged (dashed = 4 KiB baseline)")
        axes[2][j].set_xticks(range(len(configs)), [E3_LABEL[c] for c in configs], fontsize = 7)
    axes[0][0].legend(title = "pattern")
    fig.suptitle("E3 · khugepaged tunables: scan_sleep_millisecs / pages_to_scan, max_ptes_none, khugepaged/defrag · median of 3 passes", y = 1.0)
    fig.tight_layout()
    save(fig, "E3_khugepaged_knobs.png")
    (d.groupby(["config", "test", "policy", "pattern"])
     .agg(huge_mib = ("anon_huge_kib", lambda v: v.median() / 1024), rss_mib = ("rss_kib", lambda v: v.median() / 1024),
          steady_ns_per_op = ("steady_ns_per_op", "median"), dtlb_miss_rate = ("dtlb_miss_rate", "median"))
     .reset_index().to_csv(DATA / "E3_summary.csv", index = False))


# ------------------------------------------------------------------ E4
def e4(df: pd.DataFrame) -> None:
    d = df[(df.exp == "E4_mthp") & (df.status == "ok")]
    if d.empty:
        return
    d = d.assign(size_kib = d.config.str.extract(r"size_(\d+)kB")[0].astype(int))
    sizes = sorted(d.size_kib.unique())
    patterns = ["dense", "sparse", "random"]
    pattern_color = {"dense": "#257de0", "sparse": "#f47230", "random": "#00b894"}
    fig, axes = plt.subplots(3, 3, figsize = (12, 8.5), squeeze = False, sharex = True)
    for j, test in enumerate(TESTS):
        for i, (metric, label) in enumerate([("cold_ns_per_page", "population ns / 4 KiB page"),
                                             ("steady_ns_per_op", "steady ns / op"),
                                             ("rss_kib", "RSS (MiB)")]):
            ax = axes[i][j]
            for pattern in patterns:
                sub = d[(d.test == test) & (d.pattern == pattern)]
                scale = 1024 if metric == "rss_kib" else 1
                stats = [med_err(sub[sub.size_kib == s][metric] / scale) for s in sizes]
                ax.errorbar(sizes, [s[0] for s in stats], yerr = np.array([[s[1] for s in stats], [s[2] for s in stats]]),
                            color = pattern_color[pattern], lw = 2, marker = "o", ms = 5, capsize = 2, label = pattern)
            ax.set_xscale("log", base = 2)
            ax.set_xticks(sizes, [f"{s}k" for s in sizes], fontsize = 7)
            if j == 0:
                ax.set_ylabel(label)
            if i == 0:
                ax.set_title(test)
            if metric == "rss_kib":
                ax.set_yscale("log")
    axes[2][1].set_xlabel("mTHP folio size enabled (4k = none)")
    axes[0][0].legend(title = "pattern")
    fig.suptitle("E4 · mTHP sizes (hugepages-<N>kB/enabled=madvise, others never; MADV_HUGEPAGE) · median of 5 passes", y = 1.0)
    fig.tight_layout()
    save(fig, "E4_mthp_sizes.png")
    (d.groupby(["size_kib", "test", "pattern"])
     .agg(cold_ns_per_page = ("cold_ns_per_page", "median"), steady_ns_per_op = ("steady_ns_per_op", "median"),
          rss_mib = ("rss_kib", lambda v: v.median() / 1024), dtlb_miss_rate = ("dtlb_miss_rate", "median"))
     .reset_index().to_csv(DATA / "E4_summary.csv", index = False))


# ------------------------------------------------------------------ E7 (selective_reclaim)
E7_POLICIES = ["disabled", "always", "selective", "selective_reclaim"]
E7_PATTERNS = ["dense", "random", "phase", "partial", "sparse"]


def e7(df: pd.DataFrame) -> None:
    d = df[(df.exp == "E7_reclaim") & (df.status == "ok")]
    if d.empty:
        return
    main_ = d[d.config == "main"]
    if not main_.empty:
        fig, axes = plt.subplots(3, 3, figsize = (14, 9), squeeze = False, sharex = True)
        for j, test in enumerate(TESTS):
            sub = main_[main_.test == test]
            grouped_bars(axes[0][j], sub, "rss_kib", E7_PATTERNS, "pattern", E7_POLICIES, 1024)
            grouped_bars(axes[1][j], sub, "anon_huge_kib", E7_PATTERNS, "pattern", E7_POLICIES, 1024)
            grouped_bars(axes[2][j], sub, "steady_ns_per_op", E7_PATTERNS, "pattern", E7_POLICIES)
            axes[0][j].set_title(test)
        axes[0][0].set_ylabel("resident memory after run (MiB)")
        axes[1][0].set_ylabel("AnonHugePages (MiB)")
        axes[2][0].set_ylabel("steady time per op (ns)")
        fig.suptitle("E7 · reclaim vs baselines · 512 MiB, 2 s steady phase, temporary swap file · median of 5 passes",
                     y = -0.01, fontsize = 8, color = INK2)
        fig.tight_layout()
        policy_legend(fig, E7_POLICIES, 1.05)
        save(fig, "E7_reclaim_main.png")
        (main_.groupby(["test", "pattern", "policy"])
         .agg(rss_mib = ("rss_kib", lambda v: v.median() / 1024), swap_mib = ("swap_kib", lambda v: v.median() / 1024),
              huge_mib = ("anon_huge_kib", lambda v: v.median() / 1024), steady_ns_per_op = ("steady_ns_per_op", "median"),
              cold_ms = ("cold_ns", lambda v: v.median() / 1e6), sampling_faults = ("sampling_faults", "median"),
              shrunk_mib = ("shrunk_pages", lambda v: v.median() * 4 / 1024), demoted = ("demoted_regions", "median"),
              repromoted = ("repromoted_regions", "median"), reclaim_ms = ("reclaim_ns", lambda v: v.median() / 1e6),
              passes = ("rss_kib", "size"))
         .reset_index().to_csv(DATA / "E7_summary.csv", index = False))

    gap = d[d.config == "idle_gap"]
    if not gap.empty:
        tests = [t for t in ["chase", "matrix"] if t in set(gap.test)]
        fig, axes = plt.subplots(2, len(tests), figsize = (5 * len(tests), 6), squeeze = False)
        pols = ["selective", "selective_reclaim"]
        for j, test in enumerate(tests):
            sub = gap[gap.test == test]
            grouped_bars(axes[0][j], sub, "rss_kib", ["dense", "phase"], "pattern", pols, 1024)
            grouped_bars(axes[1][j], sub, "steady_ns_per_op", ["dense", "phase"], "pattern", pols)
            axes[0][j].set_title(f"{test} · 1.5 s idle after population")
        axes[0][0].set_ylabel("resident memory after run (MiB)")
        axes[1][0].set_ylabel("steady time per op (ns)")
        fig.tight_layout()
        policy_legend(fig, pols, 1.08)
        save(fig, "E7_idle_gap.png")

    sens = d[d.config.str.startswith("cold_epochs_")]
    if not sens.empty:
        sens = sens.assign(cold = sens.config.str.extract(r"(\d+)$")[0].astype(int))
        fig, axes = plt.subplots(1, 3, figsize = (13, 3.4))
        pattern_color = {"dense": "#257de0", "phase": "#f47230"}
        for ax, (metric, label, scale) in zip(axes, [("rss_kib", "resident memory (MiB)", 1024),
                                                     ("steady_ns_per_op", "steady ns / op", 1),
                                                     ("demoted_regions", "demotions per run", 1)]):
            for pattern in ["dense", "phase"]:
                colds = sorted(sens.cold.unique())
                stats = [med_err(sens[(sens.pattern == pattern) & (sens.cold == c)][metric] / scale) for c in colds]
                ax.errorbar(colds, [x[0] for x in stats], yerr = np.array([[x[1] for x in stats], [x[2] for x in stats]]),
                            color = pattern_color[pattern], lw = 2, marker = "o", ms = 5, capsize = 2, label = pattern)
            ax.set_xscale("log")
            ax.set_xticks(colds, [str(c) for c in colds])
            ax.set_xlabel("reclaim_cold_epochs (× 100 ms)")
            ax.set_ylabel(label)
        axes[0].legend(title = "chase pattern")
        fig.suptitle("E7 · sensitivity to the cold threshold (selective_reclaim) · median of 5 passes", y = 1.03)
        fig.tight_layout()
        save(fig, "E7_cold_epochs.png")

    timeline_dir = RESULTS / "E7_reclaim" / "timeline"
    if timeline_dir.exists():
        cases = [("phase", 0, "chase · phase"), ("partial", 0, "chase · partial"), ("dense", 1500, "chase · dense, 1.5 s idle gap")]
        fig, axes = plt.subplots(2, 3, figsize = (14, 6), squeeze = False, sharex = "col")
        for j, (pattern, wait, title) in enumerate(cases):
            for policy in ["selective", "selective_reclaim"]:
                path = timeline_dir / f"chase_{pattern}_wait{wait}_{policy}.csv"
                if not path.exists():
                    continue
                t = pd.read_csv(path)
                t = t[t.rss_kib > 0]
                axes[0][j].plot(t.t_ms / 1000, t.rss_kib / 1024, color = POLICY_COLOR[policy], lw = 2, label = policy)
                axes[1][j].plot(t.t_ms / 1000, t.anon_huge_kib / 1024, color = POLICY_COLOR[policy], lw = 2, label = policy)
            axes[0][j].set_title(title)
            axes[1][j].set_xlabel("time since start (s)")
        axes[0][0].set_ylabel("RSS (MiB)")
        axes[1][0].set_ylabel("AnonHugePages (MiB)")
        axes[0][0].legend()
        fig.suptitle("E7 · memory over time (polled every 20 ms) · 512 MiB arena", y = 1.0)
        fig.tight_layout()
        save(fig, "E7_timeline.png")


def main() -> None:
    DATA.mkdir(exist_ok = True)
    PLOTS.mkdir(exist_ok = True)
    df = load()
    df.to_csv(DATA / "samples.csv", index = False)
    print(df.groupby(["exp", "status"]).size())
    for fn in (e1, e2, e3, e4, e7):
        fn(df)


if __name__ == "__main__":
    main()
