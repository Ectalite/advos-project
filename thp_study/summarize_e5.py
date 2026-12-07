#!/usr/bin/env python3
"""Summarize E5 (defrag under fragmentation) into thp_study/data/E5_summary.csv and thp_study/E5_SUMMARY.md.

Run with the plotting venv:  ../.venv-thp/bin/python thp_study/summarize_e5.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

STUDY = Path(__file__).resolve().parent
sys.path.insert(0, str(STUDY))
import analyze  # noqa: E402

E5 = analyze.RESULTS / "E5_fragmentation"
KEYS = ["test", "pattern", "policy", "defrag", "cond"]


def main() -> int:
    df = analyze.load()
    df = df[(df.exp == "E5_fragmentation") & (df.status == "ok")].copy()
    if df.empty:
        print("no E5 samples")
        return 1
    df["cond"] = df["config"].str.split("__").str[0]
    df["huge_pct"] = 100 * df["anon_huge_kib"] / df["rss_kib"].where(df["rss_kib"] > 0)

    runs = []
    for done in E5.glob("*/DONE.json"):
        meta = json.loads(done.read_text())
        v = meta.get("vmstat_delta", {})
        runs.append({**{k: meta[k] for k in ("test", "pattern", "policy", "defrag", "cond")},
                     "free_in_2m_blocks_mib": meta["buddy_before"]["free_in_2m_blocks_mib"],
                     "compact_stall": v.get("compact_stall", 0), "compact_fail": v.get("compact_fail", 0),
                     "thp_fault_alloc": v.get("thp_fault_alloc", 0), "thp_fault_fallback": v.get("thp_fault_fallback", 0),
                     "thp_collapse_alloc": v.get("thp_collapse_alloc", 0),
                     "pgmigrate_success": v.get("pgmigrate_success", 0)})
    runs = pd.DataFrame(runs).groupby(KEYS).median(numeric_only = True)

    table = (df.groupby(KEYS)
               .agg(n = ("steady_ns_per_op", "size"), steady_ns_per_op = ("steady_ns_per_op", "median"),
                    cold_ns_per_page = ("cold_ns_per_page", "median"), huge_pct = ("huge_pct", "median"),
                    dtlb_miss_rate = ("dtlb_miss_rate", "median"))
               .join(runs))
    analyze.DATA.mkdir(exist_ok = True)
    table.round(4).to_csv(analyze.DATA / "E5_summary.csv")

    # Fragmented / clean slowdown per configuration.
    wide = table[["steady_ns_per_op", "cold_ns_per_page"]].unstack("cond")
    ratio = pd.DataFrame({
        "steady_frag/clean": wide[("steady_ns_per_op", "fragmented")] / wide[("steady_ns_per_op", "clean")],
        "cold_frag/clean": wide[("cold_ns_per_page", "fragmented")] / wide[("cold_ns_per_page", "clean")],
    })
    lines = ["# E5 - THP `defrag` under fragmented memory", "",
             "Medians over repetitions; one driver invocation per sample, memory re-fragmented before each.",
             "`free_in_2m_blocks_mib` is the free memory sitting in >= 2 MiB blocks just before the run",
             "(near 0 = fully fragmented). vmstat columns are per-run deltas (system-wide).", "",
             "## Per configuration", "", table.round(3).reset_index().to_markdown(index = False), "",
             "## Fragmented / clean ratio", "", ratio.round(3).reset_index().to_markdown(index = False), ""]
    (STUDY / "E5_SUMMARY.md").write_text("\n".join(lines))
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
