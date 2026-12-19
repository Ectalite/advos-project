# Review 2 of the report

**Reviewed:** `report/main.tex` in the working tree (2026-12-19): commit `d29afe35` plus the uncommitted cut to 8 pages. The PDF has 9 pages: the body ends on page 8, and the references and Appendix A are on page 9.

**Scope:** correctness of the figures, tables and numbers; consistency; coverage of the guidelines.

**Checked against:**
- the project guideline (`guidelines/Projects guideline.pdf`) and the grading scheme (`guidelines/Project grading.png`);
- the study data (`thp_study/data/*.csv`) and notes (`thp_study/REPORT.md`, `E14_COMPARISON.md`, `MTHP_KHUGEPAGED_RETRY.md`, `E13c_SUMMARY.md`);
- the chart sources (`report/charts/*.tex`, `make_report_charts.py`, `thp-slides/charts/make_charts.py`);
- the PDF, rendered at 300 dpi.

Section numbers are as printed (Evaluation is §6). Line numbers refer to `main.tex` as reviewed.

## Summary

Every figure plots the values in the study data:
- Figure 2: E8, E9.
- Figure 3: E6.
- Figure 4: E13, computed from the CSV.
- Figure 5: E8, E11a.
- Figure 6: E12.

Tables 3, 4 and 5 match their data exactly. Table 1 matches except one rounding (1.8). Table 2 has 8 of 24 cells off by 0.01–0.02 (1.7).

The findings that matter most:

1. **Undisclosed settings (1.1).** Table 1, Tables 2–4 and Figure 4 were measured with two non-default THP settings: `defrag=always` and `use_zero_page=0`. With the default `use_zero_page=1` on Linux 6.8, hash obtains no huge pages under `always`.
2. **GAPBS dTLB under `always` (1.2).** The 16.6% miss rate is reported as stable. After a reboot, the same configuration measured 1.4–14.4%.
3. **Wrong or overstated claims (1.3–1.6).** Four sentences in §6.2, §6.3 and §6.6:
   - a misquoted kernel fault cost;
   - a `madvise` claim that Redis's fork time contradicts;
   - a thread result that mixes two baselines;
   - "left at 4 KiB pages" for regions that partly ended up in huge pages.

**Findings by section:**

| Section | Findings |
|---|---|
| 1. Figures, tables and numbers | 11 |
| 2. Consistency | 11 |
| 3. Guideline coverage | 4 |
| 4. Writing and typesetting | 4 |

**Review 1:** most findings are fixed. These remain open:
- 1.10, reproducibility (here 1.10 and 1.11);
- 2.5, terminology, partly (here 2.5 and 2.8);
- 3.3, the x axis of Figure 6 (here 1.9);
- 5.6, typesetting, now worse (here 4.4).

**Page budget:** the body fills page 8. Most fixes are a clause; the few that add lines are listed under "Page budget" at the end, with places to cut.

## Guideline and grading coverage

| Requirement | Source | Where | Status |
|---|---|---|---|
| Three benchmarks on aligned, private anonymous arenas, initially 4 KiB pages | guideline | §3.1, §4 | Covered |
| Handler that records density and runs per 2 MiB region, unregisters safely, queues a worker, promotes with synchronous `MADV_COLLAPSE` | guideline | §3.1, Figure 1 | Covered |
| Compare 4 KiB pages, `always`, khugepaged after 4 KiB population and the policy | guideline | Table 2 | Covered on the pointer chase. Not for phase (3.2) or the external programs (stated). |
| Dense, sparse, random and phase-changing workloads | guideline | Table 4, §6.4 | Covered |
| Metrics: end-to-end time, cold-start overhead, RSS, THP coverage, TLB misses, collapse cost | guideline | §2, Tables 1–5, §6.5 | Covered; one dTLB value unstable (1.2) |
| Within 5% of `always` with fewer huge pages | guideline | §6.5, Table 4 | Covered; "within" undefined (3.3) |
| Cases where first touches fail to predict later use | guideline | §6.4 | Covered |
| Analysis of 3 benchmarks: TLB behaviour and huge-page sensitivity | deliverable | Table 1, §6.1 | Covered, but the hash row needs an unstated setting (1.1) |
| Handler and configurable policy, with correctness and race tests | deliverable | §3, §3.5 | Covered |
| Reproducible evaluation | deliverable | §5, Appendix A | Partly (1.10, 1.11) |
| glibc vs TCMalloc on an allocation-heavy workload, identical THP settings | deliverable; grading 20% | §6.7, Table 5 | Covered |
| References: THP, userfaultfd, `MADV_COLLAPSE`, collapse restrictions, Temeraire | guideline | [1], [6], [5], [5]+[1], [14] | Covered |
| Thread count, allocators, TLB sensitivity | grading 50% | §6.1, §6.6, §6.7 | Covered |
| Handler that promotes without any policy | grading 50% | §6.2, Figure 2 | Covered |
| Configurable policy; compare metrics and their benefits | grading 30% | §3.1, Table 3 | Covered |
| Allocators "w/ different policies", performance and coverage for each case | grading 20% | Table 5 | Partly: one policy only (3.1) |
| At most 8 pages | course rule | body pp. 1–8 | Met, assuming references and appendix do not count |

## 1. Figures, tables and numbers

### 1.1 Undisclosed THP settings behind the synthetic results (major)
**Where:**
- Table 1 caption (line 190);
- Configurations paragraph (line 161);
- captions of Tables 2–4 and Figure 4.

**Problem:** E1, E13 and E14 set `defrag=always` and `use_zero_page=0` for every sample:
- REPORT.md, finding 1: "Results at 512 MiB, `defrag=always`, `use_zero_page=0`";
- finding 17, Host settings;
- finding 18, E14 setup.

The report never says so. The kernel defaults are `defrag=madvise` and `use_zero_page=1`. The hash workload reads each page before writing it. On Linux 6.8 that read maps the huge zero page, and the write then splits it into 4 KiB pages (REPORT.md finding 15: 25,646 `thp_split_pmd`).

Hash · dense under `always`, Linux 6.8, E1 (`data/E1_summary.csv`), with each column's `defrag` value:

| | `use_zero_page=0`, `defrag=always` (used) | `use_zero_page=1`, `defrag=madvise` (defaults) |
|---|---|---|
| Huge pages | 512 MiB | 0 MiB |
| Steady state, `always` vs `never` | −31% (70.1 vs 100.9 ms) | −1% (99.4 vs 100.1 ms) |
| dTLB miss rate | 6.3% → 1.0% | 6.3% → 6.3% |

So the hash row of Table 1 and the sentence "huge pages remove 31–43% of their steady-state time" hold only with `use_zero_page=0`. The pointer chase and the matrix scan write first, so `use_zero_page` does not affect them.

**Fix:**
- In Methodology, add: "The synthetic workloads run with `defrag=always` and `use_zero_page=0`. With `use_zero_page=1` (the default), Linux 6.8 maps the huge zero page on hash's first read and splits it on the first write, so hash gets no huge pages under `always`."
- Add the two settings to Table 1's caption.

### 1.2 GAPBS's dTLB miss rate under `always` is not stable either (major)
**Where:** §6.3, line 227; Limitations, line 387.

**Problem:** §6.3 keeps "31.6% with 4 KiB pages to 16.6% with `always`" as a stable result, and calls only the handler unstable. E14 re-ran the same configurations on the same kernel after a reboot (`data/E14_runs.csv`, `sys_dtlb_miss_pct`):

| Configuration, Linux 6.8 | E6, per run | E14, per run |
|---|---|---|
| 4 KiB pages | 31.6, 31.6, 31.6% | 31.6, 31.6, 31.6% |
| `always` | 16.7, 15.9, 16.7% | 14.4, 3.2, 1.4% |
| Handler 384/256 | 12.9, 12.9, 5.1% | 8.0, 1.0, 1.7% |
| Handler 256/64 | – | 4.9, 28.8, 2.7% |

Only 4 KiB pages are stable. This matches the explanation in Limitations: with nested paging, a guest huge page can still use 4 KiB TLB entries.

**Fix:**
- In §6.3, keep only the 4 KiB value, or give the `always` range across both boots (1.4–16.7%).
- In Limitations, write "(… on Linux 6.17 and 7.3; 1.0–28.8% with `always` or the handler on 6.8)".

### 1.3 The kernel's population cost is misquoted
**Where:** §6.3, line 229: "against 1.3–2.4 µs per page when the kernel handles the faults".

**Problem:** 1.3–2.4 µs is the range with `always` (one fault per 2 MiB). With 4 KiB pages, the kernel takes 2.2–4.7 µs per page. The handler's 10–15 µs covers all three workloads, hash included, so the comparison range must include hash as well.

Population time per page, E1, dense pattern:

| µs per page | chase | hash | matrix |
|---|---|---|---|
| 4 KiB pages | 2.18 | 4.65 | 2.50 |
| `always` | 1.30 | 2.43 | 1.61 |
| Handler, 384/256 | 9.94 | 10.76 | 10.55 |

With the random pattern, the handler takes 12.4–14.1 µs per page.

**Fix:** "against 2.2–4.7 µs per page with 4 KiB pages and 1.3–2.4 µs with `always`".

### 1.4 Redis's fork time contradicts the `madvise` claim
**Where:** §6.6, line 337: "Neither handler is faster than `madvise` on a program that requests huge pages through the opt-in variables […] Fleetbench is the exception."

**Problem:** Redis uses the opt-in (`MALLOC_CONF=thp:always`). E8, Linux 6.17, time vs 4 KiB pages:

| Redis metric | `madvise` + opt-in | Handler | BPF handler |
|---|---|---|---|
| fork | 0.18 | **0.15** | **0.14** |
| LPUSH p99 | **1.25** | 2.02 | 2.02 |

On the fork, both handlers are faster than `madvise`.

**Fix:** name the second exception: "…except Redis's fork (0.15 and 0.14 vs 0.18)". Or restrict the claim to run time and throughput.

### 1.5 The GAPBS thread result mixes two baselines
**Where:** §6.6, line 339: "adds about 0.2 s per trial at every thread count, which is +10% at 1 thread and +99% at 8 threads".

**Problem:** the 0.2 s is the difference from `always`; the +10% and +99% are relative to 4 KiB pages. E11b, BFS, Linux 6.17:

| Threads | Handler − `always` (s) | Handler vs 4 KiB | `always` vs 4 KiB |
|---|---|---|---|
| 1 | 0.22 | 1.10 | 0.92 |
| 2 | 0.29 | 1.37 | 0.92 |
| 4 | 0.23 | 1.59 | 0.92 |
| 8 | 0.20 | 1.99 | 0.90 |

At 1 thread, 0.22 s is about +20% of the `always` time, not +10%. The 0.29 s at 2 threads is not "about 0.2 s".

**Fix:** "adds 0.20–0.29 s per trial over `always` at every thread count; relative to 4 KiB pages, BFS takes 1.10 at 1 thread and 1.99 at 8 threads".

### 1.6 "Left at 4 KiB pages" contradicts the coverage
**Where:** §6.2, line 214: "1,453 of 1,599 Redis regions (91%) were left at 4 KiB pages; Redis kept 0.6 of 3.1 GiB in huge pages".

**Problem:**
- **Redis (E9, medians of 3, `data/E9_runs.csv`).** The handler promoted 146 regions (292 MiB) and failed on 1,453. Yet 612 MiB were in huge pages, so about 160 of the "failed" regions were later mapped by huge pages through another path. One plausible path is khugepaged: the handler had already called `MADV_HUGEPAGE` on them. This was not verified.
- **GAPBS.** The region counts are summed over all trials: 8,245 regions are 16.1 GiB, against 3.5–4.4 GiB of coverage. The text doesn't say so.

**Fix:** "`MADV_COLLAPSE` failed for 4,208 of 8,245 GAPBS regions (51%, counted over all trials) and for 1,453 of 1,599 Redis regions (91%); Redis ended with 0.6 of 3.1 GiB in huge pages".

### 1.7 Table 2: eight cells are off by 0.01–0.02
**Where:** Table 2 (lines 248–253) and two numbers in §6.4.

**Problem:** these values were obtained by inverting speed-ups that had already been rounded to two decimals (REPORT.md finding 17). Recomputed from `data/E13_promo_sweep_summary.csv` as 1 / `steady_speedup_vs_disabled`:

| Cell | Table 2 | Data |
|---|---|---|
| dense, `always` | 0.74 | 0.73 (0.7328) |
| dense, 384/256 | 0.76 | 0.77 (0.7654) |
| dense, 256/64 | 0.74 | 0.73 (0.7342) |
| random, 384/256 | 1.59 | 1.58 (1.5828) |
| random, 256/64 | 1.22 | 1.21 (1.2131) |
| scattered 64, `always` | 2.00 | 2.01 (2.0119) |
| scattered 64, 256/64 | 1.02 | 1.03 (1.0255) |
| sparse, `always` | 2.44 | 2.42 (2.4228) |

The two numbers in the text:
- **Line 265:** "1.08 and 1.11 after the queue is empty". The data gives 1.07 (1.0713) and 1.11.
- **Line 292:** "like `always` (0.72, −28%)". The data gives 0.73 (0.7255), that is −27%.

The geometric-mean and memory rows are exact. Figure 4 and Table 3 are computed from the CSV and are exact.

**Fix:** regenerate Table 2 from the CSV, for example in `make_report_charts.py`, and correct the two numbers.

### 1.8 Rounding in §6.1 and §6.8
- **Line 194:** "memory grows 88×". The data gives 513.8 / 5.80 = 88.5×, which rounds to 89×.
- **Table 1:** "end-to-end 60× slower". The data gives 198.7 / 3.26 ms = 61×.
- **Line 382:** "With 16–64 KiB folios, the steady-state time of dense matrix is 17% higher". The data gives 16% for 16 KiB and 17% for 64 KiB (709 and 716 vs 612.5 ns/op, E12). Write "16–17% higher".

### 1.9 Chart defects

| Figure | Problem | Fix |
|---|---|---|
| 2 top, 5 top | Groups are spaced like the bars inside a group. "0.92" (BFS, `always`) sits as close to CC's bars as to BFS's. | Add a gap between program groups. |
| 4 | "always 0.96" is drawn over the grey points at 2,818 MiB. "256/64 0.87" touches the point at (2,274 MiB, 0.88). | Move the two labels, e.g. `always` to the left and down, 256/64 to the right. |
| 6 | The x axis starts at 1 s; the caption doesn't say so (open from review 1, 3.3). | Start at 0, or write "from 1 s after the collapse". |
| 2 | "same order" in the caption can be read as the same rows, but the bottom panel has 4 of the 7 programs. | "same colours". |
| 2 | Labels "10.0", "2.56" and "18.3" next to "5.2". The text says "10×" and "18×" (line 214) but "18.3×" (line 337). Figure 3 prints "29". | One precision: 2 significant digits above 3. |

### 1.10 Appendix A does not reproduce every result
**Where:** lines 410–434.

**Problem:**
- **Figure 3's handler series and §6.3 need `E6_SET=interpose`.** `run_external.py` line 13: the default set (`kernel`) has no handler runs. The row gives no set.
- **Every row that sets `E6_SET` also needs `E6_EXP`.** Without it, the results go to `E6_external`, the default (line 58). REPORT.md, "Reproduce", uses `E6_EXP=E8_bpf_fault`, `E9_eager`, `E10_external`, `E11_external` and `K73ext_clean`.
- **The Figure 2 row omits the `E6_SET=` prefix** that the other rows use.
- **Missing rows:**
  - E13b, the interleaved-fill prototype of §6.4;
  - the GUPS re-run after a reboot in §6.3 (E14);
  - E12 for the rest of §6.8 (5, 65 and 513 MiB; +17%);
  - E11's external set for the GAPBS thread result of §6.6.

**Fix:** complete the rows.

### 1.11 The Reproducibility paragraph is still not true for E14 (open from review 1)
**Where:** line 167: "with the raw samples of every experiment except the threshold sweep".

**Problem:**
- **440 E14 log files are untracked,** because `.gitignore` ignores `*.log`: 192 in `E14_external`, 242 in `E14_newpol`, 6 in `E14_pipeline`. For the synthetic runs (`E14_newpol`) the `.json` samples are tracked. For the external programs the `.log` holds the measured values (for GAPBS, the trial times); only `DONE.json` and the `.perf` files are tracked.
- **E13b also has no raw samples,** only `data/E13b_burst_prototype_summary.csv`.

**Fix:**
- Commit the logs: `git add -f thp_study/results/E14_*`.
- Write "except the threshold sweep and its prototype (E13, E13b)".

## 2. Consistency

### 2.1 The abstract calls the handler a policy
**Where:** line 39: "We implement a user-space policy that observes the first touch…"

**Problem:** §2 (line 72) defines the *handler* as the program and the *policy* as its promotion rule. The next sentences of the abstract say "the handler".

**Fix:** "We implement a user-space handler that…".

### 2.2 The conclusion double-counts the collapse
**Where:** line 401: "a user-space round trip per first touch before promotion (10–15 µs per page, …), 1.1–1.3 ms per collapse".

**Problem:**
- **The 10–15 µs includes the collapse.** It is population time per page, including the synchronous collapse (§6.3, line 229). Attributing it to the round trip counts the collapse twice.
- **The 1.1–1.3 ms is the dense case only.** Random regions take 2.5–6.4 ms (§6.5). The abstract says "per dense region"; the conclusion drops it.

**Fix:** "a user-space round trip per first touch before promotion (population takes 10–15 µs per page, against 2.2–4.7 µs with 4 KiB pages), 1.1–1.3 ms per collapse of a dense region, and …"

### 2.3 The abstract doesn't name the pointer chase
**Where:** line 39: "on a 24-case threshold sweep, … give −13%".

**Problem:** the −13% is the pointer chase; on the matrix scan no threshold changes the time by more than 5%. The conclusion says "on the pointer-chase sweep".

**Fix:** "on a 24-case pointer-chase sweep".

### 2.4 "Linux 7.2 and later" generalises one kernel
**Where:** abstract (line 39); introduction (line 55).

**Problem:** the behaviour was observed on 7.3.8 only. 7.2 is the release that added mTHP collapse.

**Fix:** "observed on Linux 7.3.8 (khugepaged collapses into mTHP sizes since 7.2)".

### 2.5 The same series has different names in different figures

| Series (colour) | Figure 2 | Figure 3 | Figure 4 | Figure 5 | Text |
|---|---|---|---|---|---|
| Handler, 384/256 (orange) | handler, 384/256 | handler, 384/256 | 384/256 | userfaultfd | handler; `userfaultfd` handler in §6.6 |
| BPF handler (green) | – | – | – | BPF | BPF handler |
| 4 KiB pages (grey) | – | – | 4 KiB pages | 4 KiB | 4 KiB pages |

**Fix:** in Figure 5, use "handler" and "BPF handler" in the legends.

### 2.6 The three bar charts of the external programs are laid out differently

| | Figure 2 (6.17) | Figure 3 (6.8) | Figure 5 top (6.17) |
|---|---|---|---|
| Rows | GUPS, PageRank, CC, BFS, Redis fork, quotes, algo. | GUPS, PageRank, Redis fork, Fleetbench, CC, BFS, quotes, algo. | GUPS, CC, BFS, quotes, algo. |
| x axis | 0.1–30× | 0.1–40× (ticks to 30×) | 0.4–30× (ticks from 0.5×) |

The data for the missing rows exists:
- **E8:** Fleetbench 0.88 / 0.93 / 0.94; PageRank 0.68 / 0.71 / 0.67; Redis fork 0.14 / 0.15 / 0.14.
- **E9 (no policy):** Fleetbench 0.92.

**Fix:**
- Use one row order (Figure 3's) and one x range in all three.
- Optionally add the missing rows; each row costs about 2 lines of height.

### 2.7 One configuration, three values (Linux 6.17)
BFS with the handler at 384/256 and 8 threads appears with three values:
- 2.03 (E8): §6.2, §6.6, Figures 2 and 5;
- 2.00 (E10): Table 5;
- 1.99 (E11): §6.6, "+99%".

CC appears as 1.23 (E8) and 1.19 (E10, E11). The differences are within noise, but the reader is not told so.

**Fix:** one sentence in Methodology: "The same configuration measured in different experiments differs by up to 3%."

### 2.8 `never` and "4 KiB pages"
**Where:** Table 1 caption ("`always` vs. `never`"); §6.1 Threads, line 198 ("relative to `never`").

**Problem:** line 71 makes "4 KiB pages" the name of the baseline; elsewhere the report uses it.

**Fix:** write "4 KiB pages" in both places. Keep `never` only as a setting name (§2, §5).

### 2.9 "Clean memory" is undefined
**Where:** Figure 3 caption (line 223).

**Problem:** the report never mentions fragmented memory, so "clean memory" has no meaning for the reader.

**Fix:** drop it, or define it in Methodology ("memory not fragmented before the run").

### 2.10 The Handler versions paragraph omits §6.8
**Where:** line 165.

**Problem:** K73 ran on 2026-12-09 and E13c on 2026-12-10 (REPORT.md, run dates). The handler runs of §6.8 therefore had no requeue, on a kernel where `MADV_COLLAPSE` returns `EAGAIN` while a region is written.

**Fix:** add §6.8 to the list.

### 2.11 "The five external programs" names four
**Where:** line 288.

**Problem:** the sentence reports GAPBS, GraphSAGE, GUPS and Fleetbench. Redis improves most after GraphSAGE and GAPBS: the geometric-mean speed-up vs 4 KiB pages goes from 0.98 to 1.06, and LPUSH from 70k to 93k requests/s (E14).

**Fix:** add Redis.

## 3. Guideline coverage

### 3.1 The allocator comparison uses one policy (grading, 20% block)
**Where:** Table 5, §6.7.

**Problem:**
- **One handler configuration.** The block is titled "Evaluating different allocators w/ different policies". It asks to evaluate against 4 KiB pages, `always` "and other metrics you have described in the previous case", with performance and coverage for each case. Table 5 has one handler configuration, 384/256: not the final default 256/64, the density-only or run-only triggers, or the no-policy mode.
- **No total time for the allocation workload.** The text gives population time but no total time (TCMalloc: 1,258 → 1,017 ms, −19%).

**Fix:**
- At minimum, say in §6.7 or in Limitations that the allocator comparison used 384/256 only.
- Running E10b with 256/64 would close the gap. It needs server time, and therefore Xavier's approval.
- Add the total time of the allocation workload.

### 3.2 Phase is missing from the four-way comparison
**Where:** Table 2.

**Problem:** the guideline asks to compare 4 KiB pages, `always`, khugepaged and the policy on dense, sparse, random and phase-changing workloads. Table 2 leaves out phase (its baseline is bimodal). Table 4 has phase, but only for the handler and `always`.

The data exists: E13, pointer chase, steady phase right after population: `always` 1.19, khugepaged 0.74, 384/256 1.07, 256/64 1.35.

**Fix:** add the phase row to Table 2, marked as having a bimodal baseline. Alternatively, say in the caption that the comparison is not reported for phase and why.

### 3.3 "Within 5%" is used for results far outside 5%
**Where:** §6.5, lines 317–323; abstract.

**Problem:** the sparse cases count as meeting the goal although they are 8–10× *faster* than `always`, which is not "within 5%" in the literal sense. The guideline's goal is about not losing performance.

**Fix:** define the term once in §6.5: "within 5%: at most 5% slower than `always`".

### 3.4 Cold-start overhead and RSS in the 5% comparison
**Where:** Table 4.

**Problem:** Table 4 gives time and huge pages saved, but not memory. Memory is the other half of the trade-off that the guideline names ("fewer huge pages … memory overhead"). From E1 (`data/verdict_5pct.csv`, 384/256):
- sparse: handler 6 MiB against 514 MiB under `always`;
- other patterns: equal memory (515 MiB).

**Fix:** one clause in §6.5. No table change is needed.

## 4. Writing and typesetting

### 4.1 Which steps the BPF handler replaces
**Where:** §3.4, line 124 ("replaces steps 1 to 3"); §6.6, line 337 ("Moving steps 1–3 into the kernel").

**Problem:** step 1 is the application's own access, which still happens. The BPF handler replaces steps 2 and 3, and removes the sleep in step 1.

**Fix:** "replaces steps 2 and 3, so the application thread no longer sleeps in step 1".

### 4.2 The phase bullet contradicts itself
**Where:** line 293: "a decision taken at fault time cannot be revised later. `selective_reclaim` pages out the cold regions…"

**Problem:** the second sentence describes a revision of that decision.

**Fix:** "the handler takes its decision at fault time and does not revise it; `selective_reclaim` corrects it afterwards: …"

### 4.3 A repeated sentence
**Where:** line 167.

**Problem:** "Each run records the host THP settings before it starts and restores them afterwards" repeats the last sentence of Configurations (line 161).

**Fix:** delete it from Reproducibility. This saves 2 lines.

### 4.4 Typesetting
The log reports 22 underfull boxes; review 1 counted 9.

**Vertical (6).** Columns are stretched to full height, which leaves visible gaps on page 4:
- under the "5 Methodology" heading;
- above "6 Evaluation";
- around "6.1".

Fix: `\raggedbottom` in the preamble.

**Horizontal (16):**
- the khugepaged paragraph of §2 (lines 75–76), where long `\code{}` names cannot break;
- §3.1 (line 110);
- §3.5 (lines 127–130);
- the repository URL (line 167);
- Figure 5's caption (line 333);
- the bibliography;
- the Script column of the appendix table (lines 420–431).

Fix: `\allowbreak` inside the long names. In the appendix table, `>{\raggedright\arraybackslash}p{3.1cm}`.

## Page budget

The body fills page 8 to the last few lines. Fixes that add more than a clause:

| Fix | Lines added |
|---|---|
| 1.1, settings sentence | +2 |
| 1.2 and 1.6 | +1 each |
| 3.1, 3.2 and 3.4 | +1 or +2 each |
| 2.11, Redis | +1 |

Places to cut:
- **The repeated Reproducibility sentence (4.3):** −2 lines.
- **Figure 6 into Appendix A**, next to the experiment table: −14 lines in the body. This assumes the appendix does not count towards the 8 pages, like the references.
- **Figure 2's bottom panel:** reduce it to one sentence ("coverage: GAPBS 4.4 → 3.5 GiB, Redis 3.1 → 0.6 GiB without a policy"). Saves about 10 lines.

## Appendix: what was recomputed

| Item | Source | Result |
|---|---|---|
| Table 1 | `E1_summary.csv`, `defrag=always`, `use_zero_page=0` | All values match, except "60×" (61×, 1.8). |
| Table 2 | `E13_promo_sweep_summary.csv`, `E13_promo_sweep_khugepaged_summary.csv` | 8 cells off (1.7); geomean and memory rows exact. |
| Table 3 | same CSV, best threshold per trigger mode | Exact: 0.911 / 2,370; 0.905 / 2,210; 0.872 / 2,402; 1.173 / 2,710. |
| Table 4 | `E14_synthetic_verdict.csv`, 256/64 | Exact. |
| Table 5 | `E10_summary.csv` (GUPS from update time) | Exact. |
| Figure 2 | E8 and E9 (REPORT.md findings 10, 11; `E9_runs.csv`) | All bar values and coverages match. |
| Figure 3 | E6 (REPORT.md finding 9) | Match. |
| Figure 4 | `make_report_charts.py` reads the CSV | Match. |
| Figure 5 | E8 (top), E11a (bottom) | Match. |
| Figure 6 | `MTHP_KHUGEPAGED_RETRY.md` (225,280 attempts in 10 s; 8,192 folios) | Match. |
| §6.1 external, §6.3 | E6, E14 (`E14_external_headline.csv`, `E14_summary.csv`) | Match, except the dTLB stability (1.2). |
| §6.4 | E13, E13b, E13c (`E13c_SUMMARY.md`: own CPU with requeue, 1.23×, i.e. −19%), E7, E14 | Match, except 1.7. |
| §6.5 collapse cost | `verdict_5pct.csv` | 1.05–1.31 ms per dense region at 512 MiB; "1.1–1.3" is acceptable. |
| §6.6, §6.7 | E8, E10a/b, E11a/b | Match, except 1.4 and 1.5. |
| §6.8 | K73, E12 | Match, except 1.8. |
