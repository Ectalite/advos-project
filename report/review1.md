# Review 1 of the report

**Reviewed:** `report/main.tex` at commit `3c7a53dc` (2026-12-17), 8 pages.

**Checked against:**
- the project guideline (`guidelines/Projects guideline.pdf`) and the grading scheme (`guidelines/Project grading.png`);
- the study's findings (`thp_study/REPORT.md`) and data (`thp_study/data/*.csv`, `thp_study/E14_COMPARISON.md`);
- the chart sources (`report/charts/*.tex`) and the compiled PDF.

Section numbers are as printed (Evaluation is §6). Line numbers refer to `main.tex` at the commit above.

## Summary

The report covers every deliverable in the guideline, and nearly every number in its text, tables and figures matches the study data. Tables 1–4 and all six figures were recalculated from the study's summaries.

The findings below are ordered by severity:
1. **Errors** (10): statements that are wrong or contradicted by the data.
2. **Inconsistencies** (7): numbers or names that disagree between parts of the report.
3. **Charts** (5).
4. **Gaps** (9) against the guideline and the grading.
5. **Writing and structure** (6).

Suggested order of work: the errors first, then gaps 4.1 and 4.2 (both affect grading), then the rest. Most fixes are one or two sentences. Two need a chart rebuilt: Figure 2 (1.1) and Figure 4 (3.2).

## Guideline and grading coverage

| Requirement | Source | Where | Status |
|---|---|---|---|
| Three benchmarks on aligned, private anonymous arenas, initially backed by 4 KiB pages | guideline | §3.1, §4 | Covered |
| Handler that records density and contiguous runs per 2 MiB region, unregisters safely, queues a worker and promotes with synchronous `MADV_COLLAPSE` | guideline | §3.1, Figure 1 | Covered |
| Compare 4 KiB pages, `always`, khugepaged after 4 KiB population, and the policy | guideline | §6.1, Table 2 | Partly (4.8) |
| Dense, sparse, random and phase-changing workloads | guideline | §4, §6.4, §6.5 | Covered |
| Metrics: end-to-end time, cold-start overhead, RSS, THP coverage, TLB misses, collapse cost | guideline | §2, §5, §6 | Partly (1.8, 2.3, 4.4) |
| Within 5% of `always` with fewer huge pages | guideline | §6.5, Table 3 | Covered |
| Cases where first-touch density fails to predict later use | guideline | §6.4 | Covered |
| Correctness and race tests | guideline | §3.5 | Covered |
| Reproducible evaluation | guideline | §9, Reproducibility | Partly (1.10) |
| glibc vs TCMalloc on an allocation-heavy workload under identical THP settings | guideline; grading 20% | §6.7, Table 4 | Covered |
| References: THP, userfaultfd, `MADV_COLLAPSE`, collapse restrictions, Temeraire | guideline | bibliography | Partly (4.3) |
| Thread count, allocators, TLB sensitivity | grading 50% | §6.1, §6.6, §6.7 | Covered |
| Handler that promotes without any policy | grading 50% | §6.2 | Covered (figure caption wrong, 1.1) |
| Configurable policy | grading 30% | §3.1, §6.4 | Covered |
| Compare different metrics and their benefits | grading 30% | none | Missing (4.1) |
| Performance and huge-page coverage for each allocator case, against 4 KiB pages and `always` | grading 20% | Table 4 | Partly (4.2) |

## 1. Errors

### 1.1 Figure 2's caption does not match the chart
**Where:** §6.2, caption at line 204.

**Problem:** the caption says the figure compares the handler without a policy with "the policy (384/256)". Both panels (`charts/no_policy_time.tex`, `charts/no_policy_huge.tex`) plot only `always` and the no-policy handler; the legend reads "always" and "our handler, no policy". The values the text compares against are not in the figure (BFS 2.03×, GraphSAGE algo. 18×).

**Fix:** either change the caption to "vs. `always`", or add the policy as a third series. The E8 values for the policy:

| Panel | GUPS | PageRank | CC | BFS | Redis fork | GraphSAGE quotes | GraphSAGE algo. |
|---|---|---|---|---|---|---|---|
| Time vs 4 KiB pages | 0.66 | 0.71 | 1.23 | 2.03 | 0.15 | 5.2 | 18.3 |

| Panel | GUPS | GraphSAGE | GAPBS | Redis |
|---|---|---|---|---|
| Coverage (GiB) | 8.0 | 7.4 | 4.4 | 3.1 |

### 1.2 PageRank with TCMalloc is compared with the wrong baseline
**Where:** §6.7, line 339: "PageRank with TCMalloc and the handler is 1.21× slower than with glibc".

**Problem:** Table 4 is relative to glibc with `never` (its header reads "time vs. glibc, never"). With the handler, PageRank takes 0.71 of that time with glibc and 1.21 with TCMalloc. With the handler, TCMalloc is therefore 1.70× slower than glibc (1.21 / 0.71). The 1.21× is the slowdown against glibc with 4 KiB pages, not against glibc with the handler.

**Fix:** "…is 1.70× slower than with glibc (1.21 vs. 0.71 of the glibc time with 4 KiB pages)".

### 1.3 The `madvise` claim does not hold for Fleetbench
**Where:** §6.6, line 310: "On no program is either handler faster than `madvise` when the program itself requests huge pages, because …"

**Problem:** in E8 (REPORT.md finding 10), Fleetbench takes this share of its 4 KiB time:

| Configuration | Fleetbench time vs 4 KiB pages |
|---|---|
| userfaultfd handler | 0.93 |
| BPF handler | 0.94 |
| `madvise` with opt-in | 0.99 |

Both handlers are faster than `madvise` with the opt-in. Fleetbench's statically linked TCMalloc ignores the opt-in variables (finding 9), so under `madvise` it never requests huge pages. The sentence is true only if "when the program itself requests huge pages" excludes Fleetbench, and the reader cannot know that.

**Fix:** add "except Fleetbench, whose TCMalloc ignores the opt-in".

### 1.4 The handler's advantage on GUPS does not reproduce
**Where:** §6.3, line 221.

**Problem:** the report says the handler cuts GUPS update time by 38%, against 31% for `always`, with dTLB miss rates of 25.9% and 29.1%. These numbers come from E6. E14 re-ran both on the same kernel after a reboot (`data/E14_summary.csv`):

| Run | `always`: time vs 4 KiB | Handler (384/256): time vs 4 KiB | `always`: dTLB misses | Handler: dTLB misses |
|---|---|---|---|---|
| E6 | 0.693 | 0.616 | 29.1% | 25.9% |
| E14, after a reboot | 0.616 | 0.622 | 23.2% | 23.4% |

Between the two boots, the speed-up of `always` alone moved by 12.6% on GUPS (1.442 → 1.624) and by 7.7% on Redis (1.041 → 1.121, geometric mean of four request rates), according to `E14_COMPARISON.md`.

**Fix:**
- Say that the handler matches `always` on GUPS.
- In Limitations, say that 5% is the noise within one boot, and that results moved by up to 12.6% between boots.

### 1.5 The GAPBS dTLB comparison rests on an unstable measurement
**Where:** §6.3, line 221; Limitations, line 359.

**Problem:** "On GAPBS the miss rate falls from 31.6% (4 KiB) to 16.6% (always) and 12.9% (handler)." The per-run values on 6.8 (`data/E6_runs.csv`) are:

| Configuration | dTLB miss rate per run |
|---|---|
| `never` | 31.6, 31.6, 31.6% |
| `always` | 16.6, 15.9, 16.7% |
| Handler | 12.9, 12.9, 5.1% |
| `madvise` with opt-in | 18.1, 25.0, 21.4% |

`never` and `always` are stable; the handler and `madvise` with opt-in are not. This is the same instability that the Limitations bullet attributes to the virtual machine on 6.17 and 7.3. The bullet implies that 6.8 is unaffected.

**Fix:**
- Drop the handler-vs-`always` comparison for GAPBS, or give the range.
- In Limitations, say that the instability also appears on 6.8.

### 1.6 The abstract and conclusion give one cause where the evaluation shows three
**Where:** abstract, line 39; conclusion, line 368.

**Problem:** both attribute the missed 5% goal to the userfaultfd round trip alone. The evaluation shows two more causes:
- **The collapse cost (§6.5, line 293).** Each collapse takes 1.1–1.3 ms per dense region. For 256 regions that is 0.28–0.33 s, about as long as the whole dense pointer-chase run under `always`: 0.30 s, made of 171 ms of population and 128 ms of steady state (REPORT.md finding 1).
- **The promotion queue (§6.4).** The random cases miss because promotions are still queued when the steady phase starts.

**Fix:** name all three causes in the abstract and the conclusion.

### 1.7 The matrix claim leaves out an exception
**Where:** §6.4, line 257: "No threshold changes the matrix scan by more than 5%."

**Problem:** REPORT.md finding 17 says matrix stays within ±5% "except phase, where selective is 9–15% slower than always". The phase baseline is bimodal (findings 15 and 17).

**Fix:** "except the phase pattern (9–15% slower than `always`), whose baseline is bimodal".

### 1.8 "dTLB miss rate" names three different measurements
**Where:** Methodology, line 161, says the rate comes from `perf` in user space on 6.8.

**Problem:** the report actually uses three measurements under this one name:

| Used in | Measurement | Source |
|---|---|---|
| Table 1 | The workloads' own counters: user-space loads of the main thread only | REPORT.md Limitations |
| §6.3 | Whole-process `perf`: user space, all threads | finding 9 |
| §6.7 | The allocation program's own counters, on Linux 6.17 | finding 12 |

**Fix:** define each measurement in Methodology, and say which one each table or paragraph uses.

### 1.9 The design section describes a newer handler than most results used
**Where:** §3.1, line 109 (requeue); §3.2, line 116 (shrink rule).

**Problem:** two parts of the design in §3 were added in E13c (REPORT.md finding 17), after most of the evaluation had run:
- the requeue on `EAGAIN` (up to 8 times, with a 1–64 ms backoff);
- the current shrink rule. Before E13c, 256 all-zero pages were enough to shrink a region (E7, finding 8); since E13c, the region must also fall below both promotion thresholds.

The results of §6.2, §6.3, §6.6 and §6.7 (E6, E8–E10) were measured without them. This matters most in §6.2: the 51% of GAPBS regions left at 4 KiB pages are collapses that kept returning `EAGAIN` while other threads wrote the region, and no requeue retried them. E13c showed, on the pointer chase with the promotion thread on its own CPU, that requeue removes such failures (295 failed regions without it, none with it).

Two kinds of results are not affected:
- results pinned to one CPU, where no collapse returned `EAGAIN`;
- the phase result of §6.4 (E7), because the shrink rule does not touch the page-out path.

**Fix:**
- Add one sentence in Methodology saying which results used which version of the handler.
- In §6.2, say that the failure rate was measured before requeue was added.

### 1.10 The Reproducibility paragraph overstates what is in the repository
**Where:** line 375.

**Problems:**
- **"Each experiment has one script in `thp_study/`" is wrong.**
  - One script runs many experiments: `run_study.py` runs E1–E4, E7, E10–E12, E13c and E14. `run_external.py` runs the external programs of E6, E8–E11 and E14.
  - E14 uses both scripts, through `pipeline_e14.sh`.
  - E13 and E13b ran from `old/promo_threshold_sweep`, outside `thp_study/`.
- **"The raw samples ... are in the project repository" is wrong.** `thp_study/results/` has no E13 or E13b folder; only their summaries are in `thp_study/data/`. Also, 440 E14 log files (1.8 MB) are untracked, because `.gitignore` ignores `*.log`.
- **Readers can't trace a result to its script.** The report never names the experiments.

**Fix:**
- Add the experiment ID to each caption:

  | Item | Experiment |
  |---|---|
  | Table 1 | E1 |
  | Figure 2 | E8, E9 |
  | Figure 3 | E6 |
  | Figure 4, Table 2 | E13 |
  | Table 3 | E14 |
  | Figure 5 | E8, E11 |
  | Table 4 | E10 |
  | Figure 6 | E12 |

- Commit the E14 logs with `git add -f`, and the E13 results if they still exist on the server. Otherwise, narrow the claim.
- Name the scripts per experiment, or point to the study's own reproduction notes (`thp_study/REPORT.md`, "Reproduce").

## 2. Inconsistencies

### 2.1 Two values for the same GraphSAGE result
**Where:** 8.4× in §6.3 (line 223) and Figure 3; 8.5× in §6.4 (line 261).

**Problem:** both are the handler at 384/256 on 6.8. The 8.4× comes from E6 and the 8.5× from the E14 re-run. "Same boot" on line 261 is lab shorthand that readers won't understand.

**Fix:** write "re-measured with both thresholds after a single reboot (E14)".

### 2.2 Two costs for a first touch through the handler
**Where:** 10–15 µs in §6.3 (line 223) and the conclusion (line 368); 6.58 µs in §6.6 (line 312).

**Problem:** the two numbers measure different things:
- 10–15 µs is from E1 on 6.8, and includes the synchronous collapse (REPORT.md finding 2).
- 6.58 µs is from `pop_bench` on 6.17, dense pattern, one thread.

Both 10–15 µs and the "1.3–2.4 µs for a kernel fault" next to it are population time divided by the number of pages, not the latency of one fault.

**Fix:** state what each number includes, or quote only one, and call it population time per page.

### 2.3 Three values for the collapse cost
**Where:** "about 2 ms" in §6.4 (line 265); "1.1–1.3 ms" in §6.5 (line 293).

**Problem:** the study measured three values:

| Pattern | Collapse cost per region | Source |
|---|---|---|
| Dense | 1.1–1.3 ms | E2, finding 14 |
| Random | 2.5–6.4 ms | E2, finding 14 |
| Random, 128 MiB | about 2 ms | E13 |

The guideline lists collapse cost as a required metric.

**Fix:** give the collapse cost once, per pattern, for example in §6.5.

### 2.4 The ratio convention is broken in places
**Problem:** the report uses time ratios, where values below 1 are faster. Four places break that convention:
- Line 265 uses speed-ups: "1.34× faster, like always (1.38×)".
- Line 310 says "4% faster".
- Figure 4's y axis is a speed-up (its caption says so).
- Figure 4's x axis is in GiB, while Table 2 gives memory in MiB.

**Fix:**
- Line 265: 0.75 and 0.72.
- Line 310: 0.96.
- Regenerate Figure 4 with time ratios and MiB.

### 2.5 Terminology
**Problem:**
- **Four names for one thing:**
  - "the policy" (abstract; Figure 2 caption);
  - "the handler" (most of §6);
  - "our handler" (Figure 3 legend);
  - "selective" (Figure 4 legend; §3.5).
- **Two names for the BPF variant:** §3.4 says "BPF backend"; §6.6 and Figure 5 say "BPF handler" and "BPF".
- **Two names for the baseline:** "never" and "4 KiB pages". Line 223 uses both.

**Fix:** add "handler", "policy" and "backend" to the terminology list in §2, and use one name for each.

### 2.6 An unexplained value in Table 2
**Where:** sparse row, line 247.

**Problem:** sparse is 1.16 at 256/64, that is 16% slower than 4 KiB pages, against 1.04 at 384/256. Neither threshold promotes a sparse region: RSS is 1 MiB with both, as with 4 KiB pages (REPORT.md finding 17). Once the promotion queue is empty, the two thresholds give 1.08 and 1.11, much closer. The text says 256/64 leaves sparse regions at 4 KiB pages, but does not comment on the 16%.

**Fix:** explain the value, or footnote it. It may be noise: the study's Limitations note that sparse and phase runs last only 3–20 ms, so one ~10 ms stall dominates them.

### 2.7 Two numerical slips
- **Line 259:** "only 12% of it is used". 64 of 512 pages is 12.5%.
- **Line 337:** the text says "objects of at most 8 KiB, 2 GiB", but several numbers that follow come from the 512 MiB run or span both runs (E10a, REPORT.md finding 12):

  | Number in the text | 512 MiB | 2 GiB |
  |---|---|---|
  | glibc huge pages under `always`: 6 MiB | 0 MiB | 6 MiB |
  | TCMalloc huge pages: 1 GiB | 270 MiB | 1,052 MiB |
  | Population time: −37 to −43% | −43% | −37% |
  | Page faults: 150× fewer | 150× | 166× |
  | dTLB miss rate: 3× lower | 3.1× | 2.7× |
  | 4 KiB pages: 0.40% vs 0.63% | 0.40% vs 0.63% | 0.40% vs 0.64% |

  Give the 2 GiB values, or say which run each number comes from.

## 3. Charts

### 3.1 Colours change meaning between figures
**Where:** `charts/colors.tex` and Figure 4.

**Problem:**

| Colour | Meaning in one figure | Different meaning in another |
|---|---|---|
| Green (`cbpf`) | BPF handler (Figure 5) | 256/64 thresholds (Figure 4) |
| Orange (`cuffd`) | userfaultfd handler (Figures 3 and 5) | khugepaged collapse attempts (Figure 6) |
| Dark grey (`cbase`) | 4 KiB pages (Figure 5) | folio count (Figure 6) |

**Fix:**
- Keep one meaning per colour.
- Draw Figure 6 in neutral colours.
- In Figure 4, use the existing `cuffdold` and `cuffdnew` colours for 384/256 and 256/64.

### 3.2 Figure 4 does not match the other figures
**Where:** line 231.

**Problem:**
- It is a raster PNG; the other figures are vector TikZ.
- It uses a sans-serif font; the others use the text font.
- It has its own title, and its labels are about 5 pt at column width.
- Its "1/1 (promote on first touch)" label touches the x axis.

**Fix:** redraw it in TikZ like the other charts, or regenerate it with `thp_study/plot_e13.py`. In either case: size it to column width, drop the title, and use time ratios and MiB (2.4).

### 3.3 Figure 6's axes
**Where:** `charts/bug_attempts.tex`.

**Problem:**
- The y axis says "collapses (thousands)", but it plots collapse attempts and the folio count.
- The x axis starts at 1 s, not 0.

**Fix:**
- Label the y axis "count (thousands)".
- Start the x axis at 0, or say in the caption where it starts.

### 3.4 Figure 5's caption covers only the top panel
**Where:** line 306.

**Problem:** the kernel and thresholds are given only in the sentence about the top panel.

**Fix:** give them for the bottom panel too (E11 ran on Linux 6.17).

### 3.5 An unused file
`report/plots/E13_patterns_chase.png` is not used by the report.

## 4. Gaps against the guideline and grading

### 4.1 The policy metrics are not compared (grading, 30% block)
**Problem:** the grading says that "comparing different metrics and their benefits is useful". The sweep ran three triggers: density only, run only, and either (line 257). The report shows only the "either" thresholds.

The data in `data/E13_promo_sweep_summary.csv` already gives the comparison (pointer chase, 24 cases, steady-state time vs 4 KiB pages):

| Trigger | Threshold | Time vs 4 KiB | Memory (MiB) |
|---|---|---|---|
| Density only | d = 128 (best) | 0.91 | 2,370 |
| Run only | r = 64 (best) | 0.91 | 2,210 |
| Either | 256/64 (best) | 0.87 | 2,402 |
| Either | 384/64 | 0.88 | 2,274 |
| Either | 1/1 (no policy) | 1.17 | 2,710 |
| `always` | – | 0.96 | 3,072 |
| 4 KiB pages | – | 1.00 | 1,602 |

**Fix:** add one sentence or a few rows to Table 2. Each metric alone saves 9% of the time; together they save 13%. The 1/1 row also supports §6.2.

### 4.2 Allocators: coverage for each case, and the allocation workload (grading, 20% block)
**Problem:**
- **Coverage is given for GAPBS only.** The grading asks for "performance, hugepage coverage for each case", but Table 4 has no GUPS coverage. GUPS has 8.0 GiB of huge pages in every case that uses them (8,190, 8,192, 8,212 and 8,192 MiB in `data/E10_summary.csv`), and 0 under `never` and `madvise`.
- **The handler is not run on the allocation workload, and the report doesn't say why.** The program's allocator memory deliberately bypasses the container (comment at line 17 of `CS477-Proj-THP_Benchmarking/src/evaluation/allocation.c`).

**Fix:** add a GUPS coverage column, and one sentence on the allocation workload.

### 4.3 References named by the guideline are missing
**Problem:**
- **From the guideline's list:** it names THP, userfaultfd, `MADV_COLLAPSE`, collapse restrictions and Temeraire. The report cites only THP and Temeraire.
- **Other uncited claims:**
  - the Redis advice to disable THP (§4, line 146);
  - Fleetbench (§4; `papers/fleetbench.pdf` exists);
  - GUPS (§4);
  - mTHP and the Linux 7.2 khugepaged change (§2, line 74; §6.8);
  - the Arm64 contiguous bit and AMD Zen page coalescing (§9).

**Fix:** add these references.

### 4.4 "Cold-start overhead" is never named
**Problem:** the guideline lists cold-start overhead among the metrics, but the report never uses the term.

**Fix:** in the terminology list (line 69), write "Population time (the guideline's cold-start overhead)".

### 4.5 Unfavourable results are left out
**Problem:**
- **Redis latency.** The handler makes Redis's LPUSH 99th-percentile latency 2.63× that of 4 KiB pages, against 1.90× for `always` (E6, REPORT.md finding 9). §6.3 does not mention Redis latency.
- **GraphSAGE coverage with BPF.** With BPF, GraphSAGE has 4,170 MiB of huge pages, against 7,552 MiB with userfaultfd (E8, finding 10). Line 310 reports coverage only for GUPS, GAPBS and Fleetbench.

**Fix:** add one clause for each.

### 4.6 The phase result needed swap
**Where:** §6.4, line 266; Methodology, line 155.

**Problem:**
- §3.2 says `MADV_PAGEOUT` requires swap, and Methodology says "without swap except where stated". Yet no section states that the phase result (515 → 5 MiB) had swap: it used a temporary 4 GiB swap file (E7, finding 8).
- The 510 MiB were moved to swap, not freed.

**Fix:** add "(with a 4 GiB swap file; 510 MiB moved to swap)".

### 4.7 §6.5 leaves the reader to work out which cases meet the goal
**Where:** line 296.

**Problem:**
- The 3 of 12 cases within 5% end to end are the three sparse ones, but the text doesn't say so.
- The dense-and-phase bullet says the steady state "equals" `always`, while Table 3 shows up to 1.06 (hash, phase). The study attributes that value to noise: its samples range from 66 to 101 ns/op (finding 18).

**Fix:** name the sparse cases, and footnote the 1.06.

### 4.8 khugepaged is missing from two comparisons
**Problem:** the guideline asks to compare four configurations: 4 KiB pages, `always`, khugepaged after 4 KiB population, and the policy. khugepaged appears in §6.1 and Table 2, but not in Table 3 (the 5% goal) or in the results for the external programs.

**Fix:** say that khugepaged was measured only on the synthetic workloads (with fast scanning), or add it to Table 3 if the data exists.

### 4.9 Table 2 shows half of the patterns
**Where:** caption at line 253.

**Problem:**
- The table shows 6 of the 12 patterns, but the caption doesn't say so.
- The geometric mean covers all 24 cases, including phase, which the study does not interpret because its baseline is bimodal (finding 17).

**Fix:** say both in the caption.

## 5. Writing and structure

### 5.1 A "therefore" that points at the wrong sentence
**Where:** §6.4, line 259.

**Problem:** "We therefore made 256/64 the default" follows "This was not verified with cache counters". The decision follows from the geometric mean, not from the unverified hypothesis.

**Fix:** move the sentence after the geometric-mean sentence.

### 5.2 Section order
**Where:** line 370.

**Problem:** Future work comes after the Conclusion, and the Reproducibility paragraph sits inside Future work.

**Fix:**
- Use the order Limitations, Future work, Conclusion.
- Move Reproducibility to the end of Methodology (§5).

### 5.3 Figure 1's caption claims too much
**Where:** line 99.

**Problem:** "After step 4, the region is mapped by one huge page" holds only if the collapse succeeds. Without a policy, §6.2 reports 51% failures.

**Fix:** add "if the collapse succeeds".

### 5.4 Methodology overgeneralises
**Where:** line 157.

**Problem:** the text says "Each sample of a synthetic workload is a fresh, single-threaded process pinned to one CPU; each configuration has 5 passes in shuffled order." There are two exceptions:
- `pop_bench` runs 1–8 threads, with 3 repetitions (E11).
- The khugepaged experiments use 3 passes (E3, E12).

**Fix:** state both exceptions.

### 5.5 Static linking
**Where:** §3.3, line 119.

**Problem:** §3.3 says statically linked programs are not supported. Yet §4 says Fleetbench uses "a statically linked TCMalloc", and §6 reports Fleetbench results with the handler.

**Fix:** add one clause explaining why the library still sees Fleetbench's allocations.

### 5.6 Typesetting
**Problem:** the log reports 9 underfull boxes. The worst (badness 10,000) are two in the khugepaged paragraph of §2 (line 74), where long `\code{}` names cannot break, and one in the bibliography.

**Fix:** allow breaks inside the long names, or rephrase.

## Page budget

The report is at the 8-page limit. The additions in sections 4.1–4.9 and the new references need about half a column. Candidates to shorten:
- the BPF verifier details in §3.4;
- the second paragraph of §3.5;
- the Future work section.
