#!/usr/bin/env python3
"""Does the proposed policy stay within 5 % of always-THP performance while using fewer huge pages?

For every workload x pattern (E1: 512 MiB, defrag=always, use_zero_page=0; E2: 32 MiB - 2 GiB,
dense / random), compares the medians of `selective` with `always` (and `disabled` / `khugepaged`
for context) on the scope's metrics:
  end-to-end runtime (total_ns), cold start (population ns per page), steady state (ns per op),
  RSS, THP coverage (AnonHugePages), dTLB miss rate, and collapse cost (handler collapse_ns,
  total and per promoted region).
Verdict per row:
  meets goal          steady within 5 % of always AND >= 5 % fewer huge pages
  matches always      steady within 5 %, no huge-page saving (every region is dense: nothing to save)
  saves, but slower   >= 5 % fewer huge pages, steady more than 5 % slower
  misses              slower and no saving
End-to-end (incl. population) is judged separately, since the handler's first-touch cost is paid once.
Outputs: data/verdict_5pct.csv, VERDICT_5PCT.md.
Usage: ../.venv-thp/bin/python thp_study/verdict.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

STUDY = Path(__file__).resolve().parent
sys.path.insert(0, str(STUDY))
import analyze  # noqa: E402

TOL = 0.05
METRICS = {"total_ns": "median", "cold_ns_per_page": "median", "steady_ns_per_op": "median",
           "rss_kib": "median", "anon_huge_kib": "median", "dtlb_miss_rate": "median",
           "collapse_ns": "median", "promoted_regions": "median"}


def table(df: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    med = df.groupby([*keys, "policy"]).agg(METRICS).reset_index()
    wide = med.pivot_table(index = keys, columns = "policy", values = list(METRICS))
    rows = []
    for idx, r in wide.iterrows():
        g = lambda m, p: r.get((m, p), float("nan"))
        if pd.isna(g("steady_ns_per_op", "selective")) or pd.isna(g("steady_ns_per_op", "always")):
            continue
        steady = g("steady_ns_per_op", "selective") / g("steady_ns_per_op", "always")
        total = g("total_ns", "selective") / g("total_ns", "always")
        cold = g("cold_ns_per_page", "selective") / g("cold_ns_per_page", "always")
        huge_a, huge_s = g("anon_huge_kib", "always") / 1024, g("anon_huge_kib", "selective") / 1024
        saving = 1 - huge_s / huge_a if huge_a > 0 else float("nan")
        promoted = g("promoted_regions", "selective")
        collapse_ms = g("collapse_ns", "selective") / 1e6
        if steady <= 1 + TOL:
            verdict = "**meets goal**" if saving >= TOL else "matches always"
        else:
            verdict = "saves, but slower" if saving >= TOL else "misses"
        rows.append({**dict(zip(keys, idx if isinstance(idx, tuple) else (idx,))),
                     "steady sel/always": steady, "steady disabled/always": g("steady_ns_per_op", "disabled") / g("steady_ns_per_op", "always"),
                     "end-to-end sel/always": total, "cold sel/always": cold,
                     "huge MiB always": huge_a, "huge MiB sel": huge_s, "huge saving": saving,
                     "RSS MiB always": g("rss_kib", "always") / 1024, "RSS MiB sel": g("rss_kib", "selective") / 1024,
                     "dTLB miss always": g("dtlb_miss_rate", "always"), "dTLB miss sel": g("dtlb_miss_rate", "selective"),
                     "collapse ms (sel)": collapse_ms,
                     "collapse µs / region": collapse_ms * 1000 / promoted if promoted else float("nan"),
                     "steady verdict": verdict,
                     "end-to-end within 5 %": "yes" if total <= 1 + TOL else "no"})
    return pd.DataFrame(rows)


def fmt(df: pd.DataFrame) -> str:
    out = df.copy()
    for c in out.columns:
        if c in ("huge saving",):
            out[c] = out[c].map(lambda v: "n/a" if pd.isna(v) else f"{v:.0%}")
        elif out[c].dtype.kind == "f":
            digits = 2 if "/" in c and "µs" not in c else (3 if "dTLB" in c else 0)
            out[c] = out[c].map(lambda v, d = digits: "n/a" if pd.isna(v) else f"{v:.{d}f}")
    return out.to_markdown(index = False)


def main() -> int:
    df = analyze.load()
    df = df[(df.status == "ok") & (df.test != "allocation")]
    e1 = df[(df.exp == "E1_sweep") & (df.defrag == "always") & (df.use_zero_page == 0)]
    e2 = df[df.exp == "E2_scaling"].copy()
    e2["working set MiB"] = e2.regions.astype(int) * 2
    t1 = table(e1, ["test", "pattern"])
    t2 = table(e2, ["test", "pattern", "working set MiB"])
    (STUDY / "data").mkdir(exist_ok = True)
    pd.concat([t1.assign(exp = "E1"), t2.assign(exp = "E2")]).to_csv(STUDY / "data/verdict_5pct.csv", index = False)

    cols = ["test", "pattern", "steady sel/always", "steady disabled/always", "end-to-end sel/always", "cold sel/always",
            "huge MiB always", "huge MiB sel", "huge saving", "RSS MiB always", "RSS MiB sel",
            "dTLB miss always", "dTLB miss sel", "collapse ms (sel)", "collapse µs / region",
            "steady verdict", "end-to-end within 5 %"]
    counts = t1["steady verdict"].value_counts().to_dict()
    lines = ["# Is the policy within 5 % of always-THP with fewer huge pages?", "",
             "Generated by [verdict.py](verdict.py) from the 6.8 runs (E1, E2). Ratios are `selective / always` of the "
             "medians (< 1: selective faster). `huge saving` = 1 - huge(selective) / huge(always). Verdicts use the "
             "steady state (the policy's goal); end-to-end includes the one-time population cost.", "",
             "## E1: 512 MiB, every pattern (defrag=always, use_zero_page=0)", "",
             f"Steady-state verdicts: {', '.join(f'{k.strip(chr(42))} {v}' for k, v in counts.items())} (of {len(t1)}). "
             f"End-to-end within 5 %: {(t1['end-to-end within 5 %'] == 'yes').sum()} of {len(t1)}.", "",
             fmt(t1[cols]), "",
             "## E2: working-set scaling (dense / random)", "",
             fmt(t2[["test", "pattern", "working set MiB", "steady sel/always", "end-to-end sel/always", "cold sel/always",
                     "huge MiB always", "huge MiB sel", "huge saving", "collapse µs / region", "steady verdict",
                     "end-to-end within 5 %"]]), "",
             "## Where first-touch density fails to predict reuse", "",
             "- **phase** (populate every page, then reuse 4 pages per region): first touch is dense, so `selective` "
             "promotes every region like `always`, although the later working set would fit in 4 KiB pages. "
             "Nothing is saved (see the `phase` rows); `selective_reclaim` (E7) is the fix: it pages out the cold "
             "regions afterwards (RSS 515 -> 5 MiB).",
             "- **random**: every page is touched, so the final coverage equals `always` (no saving), yet the steady "
             "state is 1.2-3.8x slower. The density threshold is reached late, when a region is almost full, and "
             "collapses take 2-6 ms per region instead of ~1.2 ms (some fail and are retried: 2,166 failures over 65 "
             "E1 samples). Hypothesis, to be checked with E11's `settle_ms`: part of the promotion queue is still "
             "being drained during the measured steady phase.",
             "- **sparse**: the case the policy is built for: a few touched pages per region, so it does not promote, "
             "and RSS stays at the 4 KiB level while `always` inflates it. Here the 'saving' is real and the steady "
             "state equals the 4 KiB baseline, which is what the workload needs.", ""]
    (STUDY / "VERDICT_5PCT.md").write_text("\n".join(lines))
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
