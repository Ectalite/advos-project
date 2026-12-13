# Transparent Huge Pages — impact study on the CS477 THP benchmarks

**Run dates:** 2026-12-07 (6.8), 2026-12-08/09 (6.17), 2026-12-09 (7.3) and 2026-12-09/10 (6.8, E13) · **Host:** KVM guest, Intel Xeon Platinum 8276L (16 vCPU), 31 GiB RAM, no swap, Linux 6.8.0-149-generic (E13: 6.8.0-155-generic); findings 10–13 on `6.17.0-bpf-fault+`, findings 15–16 on mainline `7.3.8` (no bpf_fault)
**Samples:** 4,363, all `ok` (E1 2,500 · E2 360 · E3 288 · E4 405 · E5 440 · E7 370), plus **E6:** 438 runs of external benchmarks, all `ok` (3 re-run after an interposer fix, see finding 9). On 6.17: **E8** 150, **E9** 60, **E10** 48 external runs + 40 allocation samples, **E11** 36 external runs + 144 `pop_bench` runs, all `ok` (3 E8 runs re-run, finding 10), and the K617 repeat of E1–E4, plus **E8perf** (75 runs, E8's clean subset re-run with `perf`). On 7.3: the K73 repeat of E1, E3 and E4 and **K73ext** (60 external runs), and **E12** (khugepaged collapse to mTHP sizes, 336 samples), all `ok`. Back on 6.8: **E13** (promotion-threshold sweep, 9,120 samples + 240 khugepaged-reference samples) **E13b** (burst-aware prototype, 1,800 samples), **E13c** (requeue sweep 1,800 + reclaim 600 samples, [pipeline_e13c.sh](pipeline_e13c.sh)) and **E14** (256/64 vs 384/256: 240 synthetic samples + 60 external runs, [pipeline_e14.sh](pipeline_e14.sh)), all `ok`. Every sample is a fresh process pinned to CPU 3.
**Passes:** 5 independent passes per configuration (3 for E3), in a shuffled schedule.
**Reproduce:** `python3 thp_study/run_study.py [E1 E2 E3 E4]` and `python3 thp_study/run_fragmented.py` (E5) and `python3 thp_study/run_study.py E7` (reclaim; creates and removes a temporary swap file), and `python3 thp_study/run_external.py` (E6; `E6_SET=interpose` for the handler runs, after `make -C src/interpose`), then `../.venv-thp/bin/python thp_study/analyze.py`, `thp_study/summarize_e5.py` and `thp_study/summarize_e6.py`. On 6.17: `E6_SET=bpf617|eager617|alloc617|threads617 E6_EXP=E8_bpf_fault|E9_eager|E10_external|E11_external python3 thp_study/run_external.py`, `python3 thp_study/run_study.py E10 E11`, `compare_kernels.py` and `verdict.py`. On 7.3: `STUDY_KERNEL_TAG=k73 run_study.py E4 E3 E1`, `E6_SET=k73 E6_EXP=K73ext_clean run_external.py`, `compare_kernels.py k73 7.3 k617 6.17 K73ext E8perf` (and `k73 7.3 "" 6.8 K73ext E6`). E13: in `../promo_threshold_sweep`, `scripts/driver.py --environment managed`, then `scripts/run_khugepaged_reference.sh`, then `scripts/analyse.py --run-dir results/<run>` for each run (finding 17); how to run the handler on any program is in [EXTERNAL_HANDLER_HOWTO.md](EXTERNAL_HANDLER_HOWTO.md).
The progress log is in [PROGRESS.md](PROGRESS.md), raw per-sample data in [data/samples.csv](data/samples.csv), and plots in [plots/](plots/).

## TL;DR

| THP setting | Impact on these benchmarks |
|---|---|
| **`enabled`** (`never` → `always`) | **Large.** Steady state is 7–43% faster and population 36–48% faster on dense and random patterns. On sparse patterns it is a **disaster**: RSS grows ~88× (5.8 → 514 MiB) and population is ~60× slower. |
| **`use_zero_page`** | Matters **only for read-before-write code** (`hash`), and **only on 6.8**. There, with `=1` and dense data there are no THPs at all: runtime 1.4–1.7× worse; with sparse data it gives a **25× win**, because a read maps the huge zero page and avoids zeroing 2 MiB. **From 6.17 on, the write after the read allocates a real THP, so `=1` behaves like `=0`** (finding 15). No effect on matrix or chase. |
| **`defrag`** (5 modes) | **Unfragmented (E1): no measurable effect**, everything within ±5%. **Fragmented memory (E5): it decides whether you get huge pages at all.** `always` / `madvise` / `defer+madvise` compact directly and keep ~95% THP coverage, at +70–90% population cost. `defer` and `never` fall back to 4 KiB pages (≤ 1% THP), so the steady state drops to the 4 KiB baseline (chase random +22–26% vs clean memory). `selective` (`MADV_COLLAPSE`) ignores `defrag` and always compacts. |
| **khugepaged** `scan_sleep_millisecs` / `pages_to_scan` | **Controls whether `khugepaged` ever helps.** With defaults (10 s / 4096) nothing is collapsed within 3 s. At 100 ms / 65536 the full 512 MiB is collapsed, and chase gets 18% faster. |
| **khugepaged `max_ptes_none`** | **The bloat valve.** At 511 (default) sparse regions are collapsed: RSS 5.8 → 514 MiB, and sparse chase gets *slower* (50 → 91 ns/op). At ≤ 256 sparse regions are left alone, and dense or phase regions are still collapsed. |
| **khugepaged `defrag`** | No effect (measured on unfragmented memory only). |
| **mTHP sizes** (`hugepages-16kB…1024kB`) | Population cost falls up to ~40% on dense data, but steady-state gains are small (≤ 10%) until 2 MiB. Sparse RSS grows linearly with folio size (16k → 3×, 512k → 88×). Never used by read-first code (`hash`). |
| `shmem_enabled`, `max_ptes_swap`, `max_ptes_shared` | Not exercised: the workloads use private anonymous memory, the host has no swap, and nothing forks. |
| `shrink_underused` | Not present on kernel 6.8 (the driver flag is a no-op). The new **`selective_reclaim`** policy does the equivalent in user space (finding 8). |
| **`selective_reclaim`** (new, E7) | Fixes the "unused huge pages are never reclaimed" problem. **phase:** RSS 515 → 5 MiB (−99%, cold regions paged out), and the hot region keeps its huge page. **partial:** RSS 515 → 259 MiB (−50%, zero subpages freed). Costs +1–16% steady time on those patterns. With the default 1 s cold threshold, dense and random patterns are unchanged (±3%). |
| **External benchmarks** (E6: GUPS, GAPBS, Redis, fleetbench, GraphSAGE) | `always` helps all five: GUPS +44%, PageRank −35%, GraphSAGE −31%, fleetbench −10%, Redis fork 6× faster, but Redis LPUSH p99 latency nearly doubles. `madvise` gives nothing unless the app opts in. **On fragmented memory, opt-in (`MADV_HUGEPAGE`) matters more than `enabled=always`**: GUPS 1.30× vs 1.01×. The project's handler, applied through an LD_PRELOAD interposer, gives the best GUPS (1.62×) but is 1.6–36× slower on programs that keep allocating large blocks (finding 9). |
| **bpf_fault backend** (new, E8, kernel 6.17) | Handling the fault in the kernel instead of userfaultfd removes most of the handler's cost on allocation-heavy programs: BFS 2.03× → 1.19× of `never`, GraphSAGE 18× → 5.9×, same coverage on long-lived data. It still never beats `madvise` + app opt-in (finding 10). |
| **Handler without its policy** (E9) | Promoting on the first fault makes userfaultfd almost as cheap as bpf (BFS 1.22×), but up to 91% of the early collapses fail (Redis keeps 0.6 of 3.1 GiB huge). The policy's cost is the 384 userfaultfd faults it waits for; its value is the sparse case only (finding 11). |
| **Allocator** (E10) | glibc gets no huge pages from small-object churn even with `always`; TCMalloc does (population −37–43%, 150× fewer faults). With TCMalloc, the handler's BFS penalty disappears (0.91×), since reserved ranges are reused (finding 12). |
| **Threads** (E11) | The userfaultfd handler serializes first touches: population speeds up 1.6× from 1 to 8 threads vs 7–11× for the kernel and ~10× for bpf. GAPBS BFS overhead is a fixed ~0.2 s per trial, i.e. +10% at 1 thread, 2× at 8 (finding 13). |
| **Newest kernel** (7.3.8, finding 15) | Same as 6.17 within noise on every external benchmark and every handler counter (0.95–1.05); population 3–10% faster. Nothing in 6.18–7.3 changes our conclusions. The large kernel effects are all between 6.8 and 6.17: baselines 0–22% faster and the `use_zero_page` change. |
| **khugepaged → mTHP** (new in 7.2, E12) | Works, and bounds the bloat: sparse RSS 5 MiB → 17 / 65 / 257 MiB at 16 / 64 / 256 kB, vs 513 MiB at 2 MiB; `partial` data is not inflated at all below 2 MiB. But on this Intel CPU it gives no speedup, and khugepaged **retries the collapse of already-collapsed mTHP folios on every scan** (~22,000 aborted attempts/s, ~44% of a CPU at 100 ms scans; each one takes `mmap_lock` for writing and flushes the 2 MiB range), which makes dense matrix 17% *slower* at 16–64 kB. If 2 MiB is also enabled, it wins and the mTHP size is never used (finding 16). |
| **Promotion thresholds** (E13, 6.8) | The default 384/256 is too conservative. On chase, density 256 + run 64 gives 1.15× over 4 KiB (geometric mean of 24 cases) vs 1.06× for the default and 1.04× for `always`, with 22% less memory than `always`; no threshold changes anything on matrix. Selective wins because it does not promote sparse or scattered regions, where `always` and khugepaged are **2× slower**. Its one loss is `random` while promotions are still running (0.63–0.82×): every region crosses the threshold in the same burst. Once that backlog drains, random gets the full 1.34×. **256/64 is now the default.** A burst-aware prototype shows most of the loss is CPU sharing with the pinned workload; early promotion on interleaved fills mis-promotes sparse random data (finding 17). On E1 and E6 (E14), 256/64 halves the one-time cost on dense data and cuts the handler's penalty on GAPBS (0.64× → 0.87× of `never`) and GraphSAGE (0.06× → 0.10×), but changes no conclusion (finding 18). |
| **Goal: within 5% of `always` with fewer huge pages** | Met on sparse data (100% fewer huge pages, faster than `always`); dense = `always` with no saving; random misses only because promotion finishes ~0.6 s after population. End-to-end within 5%: 3 of 12 (finding 14), also with the 256/64 thresholds (finding 18). |

## What was run

The benchmarks are the project's own C workloads (`build/evaluation/release/{matrix,chase,hash,allocation}`), launched by the project driver `scripts/evaluation/driver.py`. A study harness, [run_study.py](run_study.py), wraps the driver. It also sets the knobs the driver does not manage (khugepaged, mTHP, `perf_event_paranoid=2` for dTLB counters), journals the original values, and **restores them at the end** (verified).

| Policy | Host `enabled` | Mapping advice | Notes |
|---|---|---|---|
| `disabled` | never | `MADV_NOHUGEPAGE` | 4 KiB baseline |
| `always` | always | `MADV_HUGEPAGE` | THP at fault time |
| `khugepaged` | madvise | `MADV_HUGEPAGE` after population | background collapse only |
| `selective` | madvise | userfaultfd handler + `MADV_COLLAPSE` | the project's fault-guided policy |

The access patterns:
- **dense:** every page.
- **sparse:** 4 pages per 2 MiB region.
- **random:** every page, in shuffled order.
- **phase:** populate densely, then reuse only 4 pages.

The default working set is 512 MiB (256 × 2 MiB regions).

| Experiment | What varies | Size |
|---|---|---|
| E1 full sweep | 4 policies × 4 patterns × 5 `defrag` × 2 `use_zero_page` × {matrix, chase, hash}, plus allocation | 2,500 samples |
| E2 scaling | working set 32 MiB / 128 MiB / 512 MiB / 2 GiB × {disabled, always, selective} | 360 |
| E3 khugepaged | 8 tunable combinations, 3 s observation window | 288 |
| E4 mTHP | 4 KiB baseline and each mTHP size 16k…2048k on its own | 405 |
| E5 defrag × fragmentation | {clean, fragmented} × 5 `defrag` × {always, selective} (+ disabled baseline) × {dense, random} × {matrix, chase}, 2 GiB working set, one sample per driver run | 440 |

## Findings

### 1. `enabled`: huge pages pay off on dense data and hurt sparse data
![steady](plots/E1_steady_per_op_by_policy.png)
![dtlb](plots/E1_dtlb_miss_rate.png)

Results at 512 MiB, `defrag=always`, `use_zero_page=0`, median of 5 passes:

| Workload | Steady state, disabled → always | dTLB miss rate | Population (ms) |
|---|---|---|---|
| chase · dense | 188.8 → 128.1 ms (**−32%**) | 11.1% → 2.9% | 287 → 171 (−40%) |
| chase · random | 210.5 → 119.1 ms (**−43%**) | 11.1% → 2.6% | 291 → 176 |
| hash · dense | 100.9 → 70.1 ms (**−31%**) | 6.3% → 1.0% | 612 → 320 (−48%) |
| hash · random | 111.6 → 74.5 ms (−33%) | 6.3% → 1.0% | 624 → 394 |
| matrix · dense | 886 → 822 ms (−7%) | ≈0 | 330 → 212 (−36%) |
| matrix · random | 1083 → 942 ms (−13%) | 0.1% → 0.01% | 342 → 232 |

- **Pointer-chasing and hash lookups benefit most:** they are latency-bound and miss the TLB. The sequential matrix scan is helped by the prefetcher anyway, so it barely benefits.
- **Population is cheaper with THP:** one fault per 2 MiB instead of 512 faults.
- **Sparse data is the cost.** `always` turns 4 touched pages per region into a whole 2 MiB page:

  ![cold](plots/E1_cold_per_page_by_policy.png)
  ![mem](plots/E1_memory_footprint.png)

  On chase · sparse, RSS grows from 5.8 to 514 MiB and end-to-end runtime from 3.3 to 199 ms. Almost all of that time is zeroing huge pages.

**Working-set scaling (E2).** The THP gain on chase · dense is largest when the THP-mapped set fits the second-level TLB: −43% at 32 MiB. It shrinks as DRAM latency takes over (−13% at 512 MiB, −15% at 2 GiB), but never disappears. At 2 GiB every THP fault succeeded (no `thp_fault_fallback`).

> The 2 GiB point was **re-run**. The first run overlapped an unrelated 23 GiB memory spike on the host, which caused 723 `thp_fault_fallback` and 2,096 failed collapses, and cut `selective` THP coverage by up to 12.5%. The old data is kept in `results_superseded/`, and the comparison is in `data/E2_regions_1024_rerun_comparison.txt`.

![scaling](plots/E2_scaling_steady.png)

### 2. `selective` (the project's userfaultfd policy)

- **Population is expensive:** about 10–15 µs per 4 KiB page, against 1.3–2.4 µs for the kernel's own faults. That is ~4.5× the cost of `disabled` and ~7.7× the cost of `always`, because every first touch goes through the userfaultfd handler and a synchronous `MADV_COLLAPSE`.
- **Dense pattern:** once populated, it matches `always` (chase 127 vs 128 ms, hash 71 vs 70 ms).
- **Sparse pattern:** it correctly avoids promotion, keeping RSS at 6 MiB. `always` and khugepaged with `max_ptes_none=511` both inflate sparse memory to 514 MiB.
- **Random pattern:** it is slower than *both* baselines (chase 287 ms vs 211 disabled and 119 always; hash 194 vs 112 and 75). Some random-pattern collapses fail: 2,166 failures over 65 samples. **Explained by E11 (finding 13):** random regions reach the density threshold only near the end of population, so promotion is still running ~0.6 s into the steady phase; once settled, the steady state equals `always`.
- **Bottom line:** `selective` is a good fit for long-running processes with dense regions and mixed sparsity. For short runs its population cost dominates.

### 3. `use_zero_page`: only matters for read-first access
![zp](plots/E1_zero_page_effect.png)

`hash.c::_prepare` **reads** a slot before writing it, so the first fault on each region is a *read* fault:
- **`use_zero_page=1`:** that read maps the huge zero page. The following write splits it (E1 hash recorded 25,646 `thp_split_pmd` events) and falls back to 4 KiB pages, so `always` gives **no THP**. Dense, random and phase runs are 1.4–1.7× slower. Sparse runs are **25× faster**, because no 2 MiB zeroing happens.
- **`use_zero_page=0`:** the read fault allocates a real THP.
- **Kernel-dependent (finding 15):** this is 6.8 behaviour. On 6.17 and 7.3 the write to the huge zero page allocates a new THP instead of splitting (E1 hash: 223–261 `thp_split_pmd` instead of 25,646, twice the `thp_fault_alloc`). `use_zero_page=1` then gives 512 MiB of THP and the same runtime as `=0` on every pattern: the dense penalty and the sparse win both disappear.

matrix and chase write first, so they are unaffected (±4%).

### 4. `defrag`: no effect on an unfragmented host
![defrag](plots/E1_defrag_effect_heatmap.png)

All 5 modes are within ±5% of `defrag=always` for every policy. Pass-to-pass noise is 3–6% (median coefficient of variation), as the next plot shows. With 26 GiB free, huge-page allocations succeeded without compaction, so `defrag` (when and whether to stall on compaction) never came into play. E5 (finding 4b) repeats the comparison on deliberately fragmented memory.

![noise](plots/E1_pass_variability.png)

The high-variance outliers in that plot are almost all sparse and phase runs, whose total runtime is only 3–20 ms.

### 4b. `defrag` on fragmented memory (E5)
![E5](plots/E5_defrag_fragmented.png)

**Setup ([run_fragmented.py](run_fragmented.py), [fragmenter.c](fragmenter.c)):**
- **Fragmenting:** before every *fragmented* sample, `fragmenter` fills all free RAM with 4 KiB anonymous pages and frees every other page. That leaves ~15.5 GiB free, but only as 4 KiB holes. It then takes any leftover free 2 MiB blocks with `MADV_HUGEPAGE` under `defrag=never`. Measured just before each run: **≤ 10 MiB free in ≥ 2 MiB blocks**, against 28–29 GiB when clean.
- **Compaction is the only path:** the fragmenter's pages are movable, so a THP can still be obtained, but only by compacting.
- **Clean samples:** `drop_caches` + `compact_memory` only.
- **Proactive compaction off:** `vm.compaction_proactiveness=0` for all of E5, restored afterwards. With the default of 20, kcompactd rebuilt ~1.4 GiB of free 2 MiB blocks from the holes within 10 s, which would hand huge pages even to `defrag=never`.
- **One sample per driver run:** otherwise the 2 MiB blocks freed by one sample would serve the next.
- **Size:** 2 GiB working set (1024 regions), 5 repetitions.

`always` policy (fault-time THP + `MADV_HUGEPAGE`), fragmented memory, median of 5:

| `defrag` | THP coverage | compaction stalls | chase dense: population / steady | chase random: steady | matrix dense: steady |
|---|---|---|---|---|---|
| clean memory (any mode) | 99.9% | 0 | 1.31 µs / 103 ns | 110 ns | 606 ns |
| `always` | 95.6% | 1,115 | 2.50 µs / 104 ns | 108 ns | 609 ns |
| `madvise` | 95.3% | 1,114 | 2.51 µs / 106 ns | 108 ns | 606 ns |
| `defer+madvise` | 95.8% | 1,107 | 2.49 µs / 104 ns | 108 ns | 604 ns |
| `defer` | 0.4% | 0 | 2.23 µs / 113 ns | 135 ns | 651 ns |
| `never` | 0.0% | 0 | 2.08 µs / 111 ns | 139 ns | 658 ns |
| 4 KiB baseline (`disabled`), fragmented | 0% | 0 | 2.07 µs / 115 ns | 138 ns | 656 ns |

- **Direct-compaction modes** (`always`, `madvise`, `defer+madvise`) behave the same here, because the benchmark sets `MADV_HUGEPAGE`. They pay ~1,100 compaction stalls (~290k pages migrated) per 2 GiB. Population costs +70–90% compared with clean memory, and is ~20% *slower* than plain 4 KiB faults. In exchange they keep ~95% THP coverage and the full steady-state benefit.
- **`defer`** wakes kcompactd but does not wait for it. With proactive compaction off, almost nothing is promoted during the run (≤ 1%), so it ends up like `never`.
- **`never`** has the cheapest population under fragmentation, but loses the whole THP steady-state gain. On chase random it is 29% slower than with compaction (139 vs 108 ns).
- **`selective`** (`MADV_COLLAPSE`) **ignores `defrag`**: it always compacts synchronously (~1,080 stalls) and reaches ~94% coverage in every mode. Its population cost grows by ~10% on dense data. Its random-pattern steady state gets worse when fragmented (chase 270 → 285 ns, matrix 865 → 980 ns), which adds to its existing random-pattern weakness (finding 2).
- **Matrix shows a layout effect unrelated to the TLB:** with THP off, matrix · dense still slows by 8% on fragmented memory (608 → 656 ns), and its dTLB miss rate is ≈0. The `never`/`defer` slowdown on matrix is therefore physical-page placement (scattered frames), not TLB reach. Chase, in contrast, shows the TLB effect directly: its dTLB miss rate is 5–6% with THP and 11% without.
- **Takeaway:** for a latency-sensitive process on a fragmented host, `defrag` decides whether THP happens at all. `madvise` (the kernel default) gives compaction only to regions that ask for it, which is the right trade-off. `defer` relies on background compaction, so it only helps long-lived processes and with proactive compaction enabled.

Full tables: [E5_SUMMARY.md](E5_SUMMARY.md) and [data/E5_summary.csv](data/E5_summary.csv).

### 5. khugepaged tunables (E3)
![khugepaged](plots/E3_khugepaged_knobs.png)

| Config | Collapsed in 3 s (dense) | chase dense steady (ns/op) | Sparse RSS |
|---|---|---|---|
| default 10 s / 4096 | 0 MiB | 121 (= 4 KiB baseline 120) | 5.8 MiB |
| 1 s / 4096 | 48 MiB | 115 | 53 MiB |
| 100 ms / 4096 | 448 MiB | 98 | 434 MiB |
| 100 ms / 65536 ("fast") | 512 MiB | 99 (−18%) | **514 MiB** |
| fast + `max_ptes_none=256` / 64 / 0 | 512 MiB | 94–100 | **5.8 MiB** (not collapsed) |
| fast + `khugepaged/defrag=0` | 512 MiB | 104 | 514 MiB |

- **Scan speed decides everything.** With default knobs, the `khugepaged` policy is identical to `disabled` for any process shorter than ~10 s. This also explains why the `khugepaged` policy matched `disabled` throughout E1, where there was no wait window.
- **`max_ptes_none` is the right knob to stop memory bloat.** Lowering it from 511 to 256 keeps every dense-region benefit and removes all sparse bloat.
- **Collapsing sparse regions made chase *slower*** (50 → 91 ns/op), even though dTLB misses fell. The hypothesis is in finding 6.

### 6. mTHP sizes (E4)
![mthp](plots/E4_mthp_sizes.png)

- **Dense data:** population cost falls steadily with folio size (chase 2.1 → 1.3 µs/page from 4k to 32k). Steady-state time improves only a little (chase dense 116 → 107 ns/op at 512k) until the 2 MiB PMD size (94 ns/op), which is the first size that actually saves page-table levels.
- **Sparse data:** RSS grows in proportion to folio size (5.8 MiB → 18 / 34 / 66 / 130 / 258 / 514 MiB).
- **Sparse chase from 64k upwards:** steady time jumps from 35 to ~100 ns/op, much like the sparse collapse in E3. **Hypothesis:** inside a large folio the touched pages sit at fixed, aligned physical offsets, so they all compete for the same few cache sets. With scattered 4 KiB frames the physical addresses are effectively random. This would need confirming with cache-miss counters.
- **hash:** flat across 16k–1024k. Read faults always map the 4 KiB zero page, and mTHP folios are allocated only on write faults. Only the 2 MiB size (PMD THP on read, with `use_zero_page=0`) changes hash.

### 7. allocation (glibc malloc/free churn)
![alloc](plots/E1_allocation.png)

There is no THP effect: within 1% under every policy, `defrag` and `use_zero_page` setting. `AnonHugePages` stayed at 0 even with `enabled=always`, because glibc serves these ≤ 8 KiB requests from heap and arena memory that is never 2 MiB-aligned and populated. TCMalloc does get huge pages on the same test under `always` (finding 12: population −37–43%, 150× fewer faults).

### 8. `selective_reclaim`: reclaiming unused huge pages (E7)

**Motivation.** The benchmark note said: "with the phase pattern all 514 MiB stays allocated under every policy, and Linux 6.8 has no option to shrink underused huge pages." The data splits that claim into two separate problems:

| Problem | Where it appears | Is it a huge-page problem? | Reclaim mechanism |
|---|---|---|---|
| **Cold data** | `phase`: 512 MiB written, then only 4 pages reused | No: `disabled` (4 KiB) also keeps 514.8 MiB | Detect cold regions and page them out. This needs swap, because the data is live and cannot be discarded. |
| **Zero-filled subpages** | a huge page with untouched (zero) parts, e.g. `partial` (half of each region used) or `always` on `sparse` | Yes: 4 KiB pages would not allocate them | Find all-zero subpages and release them (`MADV_DONTNEED`). This is the kernel 6.12 `shrink_underused` idea. |

**Implementation** (in `src/thp_handler.c`; new policy `THP_POLICY_SELECTIVE_RECLAIM`, driver name `selective_reclaim`):

- **Reclaim thread:** a third handler thread, next to the fault and promotion threads. Every `reclaim_interval_ms` (100) it walks the promoted regions.
- **Access sampling without root:**
  - The reclaimer sets each promoted 2 MiB region to `PROT_NONE` for one round. On a PMD-aligned huge page, `mprotect` keeps the huge mapping, which is the same mechanism as the kernel's NUMA hinting faults.
  - The first access raises SIGSEGV. A chained, async-signal-safe handler wins a CAS on `region->guard` and restores `PROT_READ|WRITE`.
  - A per-region atomic `inflight` counter ensures the reclaimer never changes protection under a handler that is about to restore it.
  - Cost: one fault per hot region per round, about 2,000 faults/s for a fully hot 512 MiB arena.
- **Zero shrink:** while the region is held `PROT_READ`, all-zero 4 KiB subpages are counted. If at least `reclaim_zero_threshold_pages` (256) are zero, they are released with `MADV_DONTNEED` and the region is marked `MADV_NOHUGEPAGE`, so khugepaged does not refill it.
  - Writers that arrive meanwhile wait in the signal handler, so no write can fall between the zero check and the release.
  - A released page reads back as zeroes, so program semantics are unchanged.
- **Cold demotion:** after `reclaim_cold_epochs` idle rounds (default **10 = 1 s**), the region is paged out with `MADV_PAGEOUT` and marked `MADV_NOHUGEPAGE`.
- **Re-promotion:** demoted regions keep being sampled. After the same number of consecutive *hot* rounds they are collapsed again with `MADV_COLLAPSE` (symmetric hysteresis).
- **Coordination with promotion:** a reclaim round is skipped while promotion collapses are pending, and the promotion thread waits while a round runs. This is because the `mprotect` VMA splits made concurrent `MADV_COLLAPSE` fail with EAGAIN.
- **Config:** three new *optional* keys under `"policy"` in config.json (`reclaim_interval_ms`, `reclaim_cold_epochs`, `reclaim_zero_threshold_pages`). Missing keys use the defaults, so old configs still load.
- **New stats in each sample JSON:** `swap_kib`, `sampling_faults`, `shrink_waits`, `shrunk_pages`, `demoted_regions`, `repromoted_regions` and others.
- **Harness additions:** a new pattern `partial` (first half of every region) and a C/driver option `--min-steady-ms`, so time-based policies see a running workload.

**Correctness.** The `correctness` workload (8 threads racing first touches and writes) was run 45+ times under a deliberately aggressive config: 2 ms rounds, 1 cold round, shrink on any zero page. That exercised every path: thousands of sampling faults, up to 270 writers waiting on a shrink, zero-page releases, demotions and re-promotions. **0 failures.**

**Benchmark setup.** zram is not built for this kernel, so a **temporary 4 GiB swap file** (`/var/tmp/thp-study.swap`) gave `MADV_PAGEOUT` somewhere to write. It was journaled and **removed afterwards**. 512 MiB arena, 2 s steady phase, CPU 3, 5 passes.

![reclaim](plots/E7_reclaim_main.png)

The main sweep ran with `cold_epochs=3`, the initial default; the sensitivity table below led to raising the default to 10. Medians:

| Workload | RSS, selective → selective_reclaim | Steady ns/op, selective → selective_reclaim (disabled) |
|---|---|---|
| chase · phase | 515 → **5.1 MiB** (510 MiB in swap) | 8.9 → 9.9 (8.8) |
| hash · phase | 515 → **5.1 MiB** | 23.6 → 25.9 (23.5) |
| matrix · phase | 515 → **5.1 MiB** | 530 → 600 (526) |
| chase · partial | 515 → **259 MiB** (= 4 KiB baseline 258) | 86.9 → 99.8 (107.6) |
| hash · partial | 515 → **259 MiB** | 52.7 → 58.5 (63.2) |
| matrix · partial | 515 → **259 MiB** | 609 → 611 (626) |
| random (all) | unchanged | +1% (no demotions) |
| sparse (all) | 6 MiB (never promoted) | unchanged |
| dense, `cold_epochs=3` | unchanged | chase +20%, hash +27%, matrix +30% (**false demotions**, see below) |

![timeline](plots/E7_timeline.png)

- **phase:** the hot region (region 0) is idle during population, so it is demoted and then re-promoted once the steady phase uses it. The 255 cold regions stay paged out.
- **partial:** each region is shrunk to its 256 used pages right after promotion. It is then 4 KiB-mapped, which is why steady time lies between `selective` and `disabled`.

**The cold threshold is the key trade-off:**

![cold](plots/E7_cold_epochs.png)

| `reclaim_cold_epochs` | chase dense: demotions / steady ns/op | chase phase RSS |
|---|---|---|
| 1 (100 ms) | 212 / 122.8 | 5.1 MiB |
| 3 (300 ms) | 166 / 112.8 | 7.1 MiB |
| **10 (1 s, new default)** | **0** (1 of 5 passes: 47) / **95.1** (selective: 92.0) | **5.1 MiB** |

- **Why dense suffers at short thresholds:** selective's population (1–1.9 s for 512 MiB) leaves early regions really idle for longer than a short threshold. They are paged out to swap, then swapped in and re-promoted, at +20–30% cost.
- **At 1 s:** dense is within 3% in pinned runs. Unpinned runs populate more slowly (~1.9 s, because of cross-CPU userfaultfd handoffs) and still show some demote/re-promote churn, about +3–6%.
- **Idle gap:** with a 1.5 s idle gap after population (`idle_gap` runs, `cold_epochs=3`), *all* regions are paged out during the gap and re-promoted afterwards. That is correct, since the memory really was idle, and the re-promotion cost appears in the steady phase (chase dense 93 → 125 ns/op).

![idle](plots/E7_idle_gap.png)

**Limits and possible next steps:**
- **Without swap, demotion frees nothing.** `MADV_PAGEOUT` only splits the huge page. Zero shrink needs no swap.
- **Kernel-side accesses during sampling:** a `read()`/`write()` syscall on a buffer inside the arena during a sampling round returns EFAULT instead of faulting. The benchmark workloads never do this; a general-purpose library would need to account for it.
- **One sampled container per process:** the signal handler has a single target.
- **Next step (not implemented):** stop ageing regions while the fault thread is still seeing first-touch faults (population in progress). That would remove the population-time false demotions without a long threshold.

### 9. External benchmarks under every THP configuration (E6)

**What ran ([run_external.py](run_external.py)).** Five unmodified external benchmarks, on the same harness as E1–E5: knobs journaled and restored, every run resumable, shuffled schedule, 3 repetitions, `compaction_proactiveness=0`.

| Case | Workload | Main metric |
|---|---|---|
| `gups` | vMitosis GUPS, 8 GiB table, 2^30 updates | GUPS |
| `gapbs` | BFS / PageRank / CC on a saved Kronecker graph (2^25 vertices, 524M edges), 8 threads | trial time |
| `redis` | 4M keys × 512 B, `redis-benchmark` GET/SET/LPUSH/LRANGE_100, then a BGSAVE fork | rps, p99, fork time |
| `fleetbench` | the 9 suites' default benchmark sets | geomean cpu_time per suite |
| `graphbench` | GraphSAGE on `bluesky_quotes` and on 20k `topologicalorder` graphs | epoch time |

- **Kernel set (378 runs):**
  - **clean memory:** `never`, `always`, `madvise` with and without app opt-in, `use_zero_page=1`, Redis's own THP opt-out, and each mTHP size.
  - **fragmented memory** (E5 fragmenter, re-run before every case): `never`, `always` × 5 `defrag`, `madvise`+opt-in × 5 `defrag`, and fast khugepaged with `defrag=defer`/`never`.
  - **App opt-in** means `glibc.malloc.hugetlb=1`, `MALLOC_CONF=thp:always` and `THP_MEM_ALLOC_ENABLE=1`.
- **Handler set (60 runs):** {clean, fragmented} × {`selective`, `selective_reclaim`}, through the LD_PRELOAD interposer described below.
- **Result:** all 438 runs succeeded. The 3 GAPBS runs of one handler configuration were re-run after an interposer fix (see the end of this finding).

All values are the median over repetitions divided by `clean__never`. Times below 1 are faster; rates above 1 are better. Full tables: [E6_SUMMARY.md](E6_SUMMARY.md), [data/E6_summary.csv](data/E6_summary.csv).

| Config | GUPS | gapbs bfs / cc / pr | redis SET rps / LPUSH p99 / fork | fleetbench (all) | graphbench quotes / algoreas |
|---|---|---|---|---|---|
| clean `always` | **1.44** | 0.93 / 0.82 / **0.65** | 1.03 / **1.90** / **0.17** | **0.90** | **0.69** / 0.99 |
| clean `madvise`, no opt-in | 1.00 | 1.00 / 1.01 / 1.02 | 1.00 / 0.99 / 1.05 | 0.99 | 1.02 / 0.99 |
| clean `madvise` + opt-in | 1.49 | 0.93 / 0.80 / 0.68 | 1.04 / 1.75 / 0.16 | 0.99 | 0.66 / 0.96 |
| clean mTHP 16k–1024k | 0.95–1.05 | ~0.97 / ~0.98 / 0.97–1.16 | ≈1 | 0.97–0.99 | 0.79–0.94 / ≈1 |
| frag `always`, defrag=always | 1.01 | 1.03 / 0.81 / 0.62 | 1.03 / 1.07 / 1.22 | 0.91 | **1.57** / 1.01 |
| frag `madvise`+opt-in, defrag=madvise | 1.30 | 0.92 / 0.79 / 0.65 | 1.04 / 1.83 / 0.19 | 1.01 | 0.68 / 0.95 |
| frag `never` | 0.90 | 1.02 / 1.01 / 1.18 | 1.03 / 0.46 / 1.24 | 1.02 | 1.01 / 1.09 |
| clean `selective` (interposer) | **1.62** | 3.18 / 1.60 / 0.72 | 1.00 / 2.63 / 0.18 | 0.93 | 8.4 / **29** |
| clean `selective_reclaim` (interposer) | 1.12 | 3.18 / 1.58 / 0.69 | 0.99 / 2.39 / 0.21 | 0.95 | 10.0 / **36** |

**Findings:**
- **THP helps all five, and most where accesses are random over a large heap.** On clean memory with `always`:
  - GUPS +44%, PageRank −35%, GraphSAGE on quotes −31%, fleetbench −10% overall (swissmap −23%, hashing/libc/stl/tcmalloc −16–17%).
  - Redis throughput barely moves (±3%), but its BGSAVE **fork gets 6× faster** (37 → 6 ms), because there are 512× fewer page-table entries to copy.
  - **Cost:** Redis LPUSH p99 latency nearly doubles (0.80 → 1.5 ms). After the fork, the first write to a shared 2 MiB page copies all 2 MiB. Redis's own default (THP off for itself, `clean__always_redis_default_optout`) removes this cost and the fork win with it.
- **`madvise` without opt-in equals `never`:** no benchmark asks for huge pages by itself. With the opt-in, glibc/jemalloc/PyTorch apps get the full `always` gain. fleetbench does not: its tcmalloc is linked statically and ignores those variables, so it stays at 0.99.
- **`use_zero_page=1`** changes nothing measurable here (GUPS 1.57 vs 1.44, otherwise within ±5%). None of these programs read large untouched areas first.
- **mTHP sizes give little:** fleetbench up to −3%, GraphSAGE quotes −6 to −21%, everything else ±5%. PageRank gets **10–16% slower** with 16k–256k folios. Only 2 MiB pays off, matching E4.
- **On fragmented memory, asking for huge pages matters more than `enabled=always`.**
  - **Why:** for regions without `MADV_HUGEPAGE`, the kernel tries compaction only lightly (`__GFP_NORETRY`), even with `defrag=always`.
  - **`always` without opt-in:** only 222–352 MiB of huge pages, so GUPS loses its whole gain (1.01). GraphSAGE quotes even gets **57% slower than `never`**, from compaction stalls that yield almost no huge pages.
  - **`madvise` + opt-in:** keeps almost everything (GUPS 1.30, gapbs 3.8 of 4.4 GiB huge, GraphSAGE 0.68).
  - **`defer`:** behaves like `never` again (E5), and fast khugepaged (100 ms / 65536) recovers part of the gain (GUPS 1.24).
- **The project's handler (through the interposer):**
  - **Best GUPS of all (1.62):** all 4096 regions of the 8 GiB table are promoted. `selective_reclaim` loses most of that gain (1.12), probably to the sampling faults of its reclaim thread (not measured separately).
  - **PageRank and Redis throughput:** close to `always`.
  - **Expensive for programs that keep allocating large blocks.** Every new block of at least 4 MiB becomes a container whose first touches go through userfaultfd:
    - BFS is 3.2× slower and CC 1.6× slower: they allocate fresh per-trial arrays.
    - GraphSAGE creates 5,150 containers per run and is **8–36× slower**.
    - Redis LPUSH p99 is 2.4–2.6× worse.
    - This is finding 2's population cost, multiplied by the number of allocations.
  - **fleetbench:** 0.93–0.95. Fragmented memory costs the handler little (`MADV_COLLAPSE` always compacts), but failed regions rise, e.g. GUPS 0 → 947.

**The LD_PRELOAD interposer ([src/interpose/](../src/interpose)).** The external benchmarks cannot call the handler's API, so `libthp_interpose.so` adds it from outside. The project's handler and container code are linked unchanged, except for a generated copy of `thp_container.c` (`gen_container.py`).
- **What becomes a container:** every `malloc`-family block and anonymous read-write `mmap` of at least 4 MiB becomes a `thp_container` with its own handler.
- **The generated copy changes two things:**
  - It drops `UFFD_USER_MODE_ONLY`. Without that change, a `read()` into a fresh buffer fails with EFAULT, as GAPBS loading its graph did. This needs `vm.unprivileged_userfaultfd=1`.
  - It can map a container at a fixed address. That lets the interposer adopt tcmalloc's reserved address ranges: tcmalloc reserves 1 GiB ranges with no access rights and makes 2 MiB pieces writable, so each range becomes one container in place.
- **Avoiding deadlocks with the program's allocator:**
  - Allocations made inside the handler come from a private memory area.
  - Handler threads come from a pool of threads started when the library loads.
  - The library binds its own symbols (`-Bsymbolic-functions`).
- **Not supported:** statically linked binaries (GUPS therefore uses its dynamic build), and a forked child (the handler threads do not exist in the child).
- **Counters:** per-process counters are in `metrics.interpose` of each run. Over all 60 runs: 0 container creation failures, and all 151 tcmalloc reservations adopted.

**Two interposer bugs, found through 2 failed runs and fixed.** In the first pass, 2 of 3 GAPBS runs with `selective_reclaim` on fragmented memory failed.
- **Symptom:** PageRank's graph load ended after 1.3–1.7 s (normally ~41 s) with **0 edges**. The process then made ~10⁹ page faults until the harness killed it at 1,800 s.
- **No other run was affected.** Every other GAPBS log shows the full 523,609,147 edges.

**Bug 1: kernel writes into a sampled region fail.**
- **Mechanism:** the reclaim thread holds a promoted region `PROT_NONE` for a sampling round (or `PROT_READ` for a zero shrink). Only user-space accesses raise the SIGSEGV that restores access. When the kernel copies file data into the region, `read()` instead returns a short count, then EFAULT.
- **Effect:** libstdc++ stops reading without reporting an error, and GAPBS builds a corrupt graph. This is the limitation finding 8 mentions, hit for real by an external program.
- **Confirmed:**
  - A `read()` logger showed the 256 MiB `offsets` read stopping at 166 MB, then `EFAULT`.
  - With the old library the race hit 4 of 8 repetitions; it needs fragmented memory, which slows the load.
  - A deterministic test (`pread` into a sampled 256 MiB buffer, 2 ms rounds) got EFAULT on 6,088 of 6,102 reads.
- **Fix (interposer):** `read`, `write`, `pread(64)`, `pwrite(64)`, `readv`/`writev`/`preadv`/`pwritev`, `recv`/`send`/`recvfrom`/`sendto`/`recvmsg`/`sendmsg` are wrapped.
  - On EFAULT for a buffer inside the reclaim container, each 2 MiB region of the buffer is touched from user space (an atomic no-op), which restores access, and the call is retried.
  - For regular files, a short `read`/`write` whose remaining buffer lies in the container is continued.
  - New counters: `efault_retries`, `efault_unresolved`, `short_continues`.
  - With the fix, the deterministic test passes: 1,089 of 1,089 reads complete and byte-for-byte correct, after 4,505 retries and 3,597 continued reads, 0 unresolved.
  - **Not covered:** glibc-internal I/O (`fread` into a large buffer) and other system calls that write to user memory.

**Bug 2: a crash became an endless loop.**
- **Without the interposer**, PageRank on a partly loaded graph simply segfaults (rc=139).
- **What went wrong:** for a fault outside its container, the handler falls back to `signal(SIGSEGV, SIG_DFL)` and lets the instruction re-run. The interposer's `signal()` wrapper, which defers the *program's* SIGSEGV changes while sampling is active, also swallowed this call. The handler therefore stayed installed, and the faulting instruction re-ran forever.
- **Fix:** `thp_handler.c` is now compiled with `signal` redirected to an interposer function that calls the real `sigaction`. It installs the default action, or the program's deferred handler if one was requested. The same crash now ends in a segfault after 6 s.

**Re-run:** the 3 runs of that configuration were re-run with the fixed library: all ok, with the full graph each time. The race did not happen in these 3 (0 retries), so the deterministic test is the direct evidence for the fix. The old runs are kept in `results_superseded/E6_external_efault_bug/`. The other 57 handler runs used the library before the fix. The fix changes nothing unless a system call fails or returns short inside the reclaim container, so their numbers stand.

**TLB, page faults and memory (E6, kernel 6.8).** Whole-process `perf` counters (user space, all threads), clean memory, medians. dTLB misses and page faults are ratios vs `never`:

| Case | dTLB miss %: never / always / selective | dTLB misses always / selective | page faults always / selective | RSS MiB never → selective |
|---|---|---|---|---|
| gups | 33.3 / 29.1 / **25.9** | 0.88 / **0.78** | n/a | 8193 → 8195 |
| gapbs | 31.6 / 16.6 / **12.9** | 0.53 / **0.41** | **0.012** / 0.99 | 4511 → 4512 |
| redis | 0.11 / 0.07 / 0.11 | **0.70** / 1.10 | **0.039** / 0.58 | 3183 → 3188 |
| fleetbench | 0.47 / **0.19** / 0.34 | **0.42** / 0.74 | **0.008** / 0.56 | 2589 → 2572 |
| graphbench | 0.16 / **0.05** / 0.22 | **0.35** / 1.58 | **0.048** / 1.31 | 7752 → **8055** |

- **Where coverage is complete and long-lived (GUPS, GAPBS), `selective` has the fewest dTLB misses of all.**
- **`selective` does not reduce page faults** (0.6–1.3× of `never`), while `always` cuts them 21–125×: until the density threshold is reached, every 4 KiB first touch is a userfaultfd fault (finding 11).
- **On Redis and GraphSAGE, dTLB misses rise despite huge-page coverage.** The counters are whole-process, so they include the handler threads. GraphSAGE has 5,150 containers per run, and Redis frees and reallocates its containers. This is a hypothesis; it was not separated per thread.
- **Memory overhead is ≤ 0.1%** except GraphSAGE (+300 MiB, +4%): the containers of freed blocks round up to 2 MiB regions.

### 10. A second backend: bpf_fault, and kernel 6.17 (E8, K617)

**Why.** finding 2 and finding 9 show that the handler's cost is the userfaultfd round trip on every first touch: a fault wakes a user-space thread, which resolves it and wakes the faulting thread again. [bpf_fault](https://github.com/bpf-fault) (SOSP'26) lets a BPF program handle page faults **inside the kernel, in the faulting thread**. We ported the interposer's `selective` policy to it (`src/interpose/bpf/`, library `libthp_interpose_bpf.so`):
- **BPF side:** it counts touches per 2 MiB region and reports regions that reach the density threshold through a ring buffer. The kernel installs an ordinary 4 KiB page. bpf_fault cannot install a 2 MiB page from the handler.
- **User-space side:** the promotion thread is unchanged (unregister, `MADV_HUGEPAGE`, `MADV_COLLAPSE`).
- **Same decision rule as `selective`** (384 touched pages, 256 contiguous), so the two backends differ only in where the fault is handled.

bpf_fault is a patched Linux 6.17, so E8 ran on `6.17.0-bpf-fault+`, on the same machine, with the same binaries and settings. Every problem found while installing it is in [BPF_FAULT_INSTALL_NOTES.md](BPF_FAULT_INSTALL_NOTES.md). Three of them affect the results:
- **`MADV_COLLAPSE` behaves differently on 6.17:** it returns EAGAIN while a region is still being written. Both handlers now sleep 1 ms and retry (`collapse_backoffs`), so E8's `selective` differs slightly from E6's.
- **fleetbench deadlocked under bpf.** The BPF object was loaded lazily, inside TCMalloc's `mprotect` while TCMalloc held its page-heap lock, and libbpf's `calloc` re-entered TCMalloc. Fixed: the library now loads the program in its constructor. The 2 affected runs were re-run.
- **No dTLB data on 6.17:** Ubuntu's `perf` wrapper refuses to run on a kernel without its own linux-tools package, so `perf` recorded nothing in E8–E11. The project's own C workloads read the counters directly and still have them (E10, finding 12). `run_external.py` now falls back to the installed 6.8 `perf` binary, which counts these events correctly on 6.17 (tested), so future runs have the columns. E8's clean subset was re-run with it (**E8perf**, 75 runs, [E8perf_SUMMARY.md](E8perf_SUMMARY.md)); E9–E11 still have none.

**Kernel check (K617, [KERNEL_617_COMPARISON.md](KERNEL_617_COMPARISON.md)).** E1–E4 and the E6 configurations were repeated on 6.17 before comparing backends:
- **Project workloads:** steady state is 3–14% faster on 6.17 (geomean per experiment and policy). Most of that is within the same-kernel noise band (5–95%: 0.98–1.12). There are two real outliers:
  - E3 matrix · phase: 3.5× slower. *Corrected after the 7.3 run (finding 15):* this is not a kernel effect. Phase/matrix steady time is bimodal on every kernel and policy (about 570 or about 2,030 ns/op per sample, even under `disabled`), so with 6 samples the median flips between the two modes.
  - `hash` with `use_zero_page=1`: 2× slower on sparse data, because 6.17 now gives it huge pages (0 → 512 MiB). This is a real kernel change (finding 15).
- **External benchmarks:** the baselines are 0–13% faster. `selective` gains more (GAPBS 1.31×, GraphSAGE 1.7×), probably from the EAGAIN backoff above. On fragmented memory, `always` without opt-in now gets far more huge pages (GUPS 222 → 2,234 MiB).
- **Conclusion:** comparisons stay within one kernel. E8–E11 are compared only with each other.

**Results (E8, [E8_SUMMARY.md](E8_SUMMARY.md); 150 runs, all ok after the re-run).** Ratios vs `clean__never` on 6.17:

| Config | GUPS | gapbs bfs / cc / pr | redis LPUSH p99 / fork | fleetbench (all) | graphbench algoreas / quotes | huge MiB (gups / gapbs / graphbench) |
|---|---|---|---|---|---|---|
| clean `always` | 1.51 | 0.92 / 0.77 / 0.68 | 1.35 / 0.14 | **0.88** | **1.00 / 0.63** | 8190 / 4500 / 7264 |
| clean `madvise` + opt-in | **1.55** | **0.91 / 0.76 / 0.64** | 1.25 / 0.18 | 0.99 | 0.98 / 0.64 | 8190 / 4500 / 7424 |
| clean `selective` (userfaultfd) | 1.51 | 2.03 / 1.23 / 0.71 | 2.02 / 0.15 | 0.93 | 18.3 / 5.2 | 8192 / 4506 / 7552 |
| clean `bpf` (bpf_fault) | 1.46 | **1.19 / 0.96** / 0.67 | 2.02 / 0.14 | 0.94 | **5.9 / 1.34** | 8192 / 4506 / 4170 |
| frag `always` | 1.08 | 0.92 / 0.75 / 0.67 | 1.99 / 0.89 | 0.90 | 1.07 / 0.85 | 2234 / 4500 / 2872 |
| frag `madvise` + opt-in | **1.49** | 0.90 / 0.74 / 0.67 | 1.89 / 0.23 | 0.97 | 0.96 / 0.64 | 7662 / 4500 / 7382 |
| frag `selective` | 1.46 | 2.05 / 1.19 / 0.71 | 2.70 / 0.23 | 0.94 | 18.5 / 5.0 | 7684 / 4496 / 5292 |
| frag `bpf` | 1.27 | 1.20 / 0.90 / 0.68 | 2.50 / 0.27 | 0.95 | 6.0 / 1.35 | 6216 / 4506 / 3768 |

- **Moving the fault into the kernel removes most of the handler's cost on allocation-heavy programs:**
  - BFS goes from 2.03× to 1.19× and CC from 1.23× to 0.96× (now faster than `never`);
  - GraphSAGE goes from 18× to 5.9× (algoreas) and from 5.2× to 1.34× (quotes).
  - The rest of the gap to `always` is the per-allocation container (registration, promotion thread) plus first touches at 4 KiB until the region is promoted.
- **Same coverage where the data is long-lived** (GUPS, GAPBS, fleetbench). On GraphSAGE bpf promotes fewer regions (21k vs 47k, 4.2 vs 7.6 GiB). Its first touch is fast enough that many short-lived blocks are freed before their promotion is processed.
- **On fragmented memory bpf loses more coverage than `selective`** (GUPS 6.2 vs 7.7 GiB, 988 vs 254 failed regions). Its faults arrive faster than the promotion thread can compact. This is a hypothesis: the queue length was not recorded.
- **Neither handler beats `madvise` + opt-in**, which matches or beats them everywhere at zero cost. The handler's distinctive value is the sparse case, where it avoids the bloat (finding 11, finding 13).
- **Handler counters:** every TCMalloc reservation was adopted in fleetbench (13 of 13), with 0 container creation failures.

**TLB and faults on 6.17 (E8perf: E8's clean subset re-run with `perf`, [E8perf_SUMMARY.md](E8perf_SUMMARY.md)).** dTLB miss % is whole-process, user + kernel; faults are a ratio vs `never`:

| config | GUPS dTLB % | GraphSAGE dTLB % (faults) | Redis dTLB % (faults) | fleetbench dTLB % (faults) |
|---|---|---|---|---|
| `never` | 32.5 | 0.137 (1) | 0.091 (1) | 0.443 (1) |
| `always` | 21.7 | 0.045 (0.05) | 0.047 (0.04) | 0.107 (0.01) |
| `madvise` + opt-in | 22.2 | 0.056 (0.03) | 0.046 (0.05) | 0.436 (1.00) |
| `selective` (userfaultfd) | 22.4 | **0.703** (1.30) | 0.111 (0.75) | 0.310 (0.56) |
| `bpf` (bpf_fault) | **20.8** | 0.145 (1.30) | 0.056 (0.54) | 0.282 (0.60) |

- Where the data is long-lived (GUPS), both handlers get the same TLB benefit as `always`.
- On GraphSAGE `selective` has **5× the dTLB miss rate of `never`**. This fits the handler's churn: the interposer's own per-allocation containers and the `mprotect`/collapse traffic around them (47k promotions per run). With bpf the rate is back at `never`'s level.
- On Redis `bpf` is close to `always`; `selective` stays slightly worse than `never`.
- Both handlers keep 4 KiB first-touch faults (0.5–1.3× `never`), as designed: they promote after the touches.
- GAPBS is left out: its whole-process dTLB rate varies 0.04–13% between repetitions of the same configuration, because of the VM's nested paging (finding 15).

### 11. The handler without its policy: promote every touched region (E9)

**Question.** How much of the handler's behaviour comes from the density policy (384 touched pages, 256 contiguous) and how much from the mechanism? E9 repeats E8's handler runs with both thresholds set to **1 page**: every region is collapsed on its first fault. These are `THP_DENSITY_THRESHOLD_PAGES=1` and `THP_RUN_THRESHOLD_PAGES=1`, described in [EXTERNAL_HANDLER_HOWTO.md](EXTERNAL_HANDLER_HOWTO.md). The run had 60 runs, all ok, on 6.17; the baselines come from E8 ([E9_SUMMARY.md](E9_SUMMARY.md)).

| Config | GUPS | gapbs bfs / cc / pr | redis LPUSH p99 / fork | fleetbench | graphbench algoreas / quotes | huge MiB (gapbs / redis / graphbench) | promoted / failed regions (gapbs) |
|---|---|---|---|---|---|---|---|
| `selective` (policy) | 1.51 | 2.03 / 1.23 / 0.71 | 2.02 / 0.15 | 0.93 | 18.3 / 5.2 | 4506 / 3128 / 7552 | 8,224 / 6 |
| `selective`, no policy | 1.44 | **1.22 / 0.95** / 0.68 | **1.09** / 0.82 | 0.92 | **10.0 / 2.6** | **3566 / 612** / 6902 | 4,037 / **4,208** |
| `bpf` (policy) | 1.46 | 1.19 / 0.96 / 0.67 | 2.02 / 0.14 | 0.94 | 5.9 / 1.34 | 4506 / 3120 / 4170 | 8,224 / 0 |
| `bpf`, no policy | 1.47 | 1.21 / 0.96 / 0.69 | 1.85 / 0.18 | 0.94 | 5.9 / 1.35 | 4510 / 3136 / 3788 | 8,243 / 1 |

All rows are on clean memory.

- **For userfaultfd, the policy's cost is the 384 faults it waits for.** Until a region reaches the threshold, each first touch is a userfaultfd round trip. With threshold 1 the region is collapsed after one round trip, and BFS falls from 2.03× to 1.22× and GraphSAGE from 18× to 10×. This is the same order of gain as moving to bpf.
- **But collapsing on the first fault often fails.** The region is still being written by other threads, so `MADV_COLLAPSE` returns EAGAIN repeatedly and the handler gives the region up:
  - GAPBS: 4,208 of 8,245 regions failed;
  - Redis: 1,453 of 1,599 failed, leaving 612 MiB huge instead of 3.1 GiB;
  - fragmented GUPS: 1,692 failed.
  - Fewer huge pages also explains Redis's better LPUSH p99 (1.09) and slower fork (0.82): there is less copy-on-write of 2 MiB pages.
- **For bpf the threshold barely matters** (all metrics within ±5%). Faults are cheap in the kernel and the promotion thread is the bottleneck either way. The exception is fragmented GUPS, where eager promotion requests compaction for every region at once: 3,472 regions failed and only 1.25 GiB was huge (GUPS 1.03).
- **The policy's real value is the sparse case.** These five benchmarks have almost no sparse 2 MiB regions, so the policy can only cost here. On the sparse pattern (pop_bench, 64 MiB) the policy promotes 0 regions and the no-policy mode promotes 32 of 32. The bloat that `always` causes there is shown in finding 1 and finding 13.

### 12. Allocator: glibc vs TCMalloc (E10)

**Setup.** TCMalloc was built as a shared library from fleetbench's own copy (`~/benchmarks/tcmalloc/libtcmalloc.so`) and loaded with `LD_PRELOAD` (`--allocator tcmalloc` in the driver, `allocator=` in `run_external.py`).
- **E10a:** the project's `allocation` churn test (≤ 8 KiB objects), 256 and 1,024 regions, `disabled` / `always`, 5 passes. `allocator_verified` was true in all 40 samples.
- **E10b:** GUPS and GAPBS under {glibc, TCMalloc} × {never, always, madvise, `selective`}, 3 repetitions ([E10_SUMMARY.md](E10_SUMMARY.md), ratios vs glibc `never`).

**E10a, allocation churn (medians):**

| Working set | Allocator | Policy | Population ms | Steady ms | Total ms | Huge MiB | Minor faults | dTLB load miss % |
|---|---|---|---|---|---|---|---|---|
| 512 MiB | glibc | disabled → always | 140 → 138 | 122 → 122 | 266 → 262 | 0 → **0** | 69k → 69k | 0.63 → 0.63 |
| 512 MiB | TCMalloc | disabled → always | 147 → **83** | 141 → 132 | 291 → **223** | 0 → **270** | 67k → **445** | 0.40 → **0.13** |
| 2 GiB | glibc | disabled → always | 547 → 548 | 697 → 695 | 1252 → 1252 | 0 → 6 | 274k → 272k | 0.64 → 0.64 |
| 2 GiB | TCMalloc | disabled → always | 585 → **367** | 668 → 626 | 1258 → **1017** | 0 → **1052** | 266k → **1.6k** | 0.40 → **0.15** |

- **This answers finding 7's open question.** glibc never gets huge pages from small-object churn, not even with `always`: its heap is not 2 MiB-aligned and grows piecemeal. TCMalloc allocates in 2 MiB-aligned hugepage-sized spans, so `always` gives it full coverage. Population is 37–43% faster, total time 19–23% faster, there are 150× fewer faults, and the dTLB miss rate falls 3×.
- **Without THP, TCMalloc already has a third fewer dTLB misses than glibc** (0.40 vs 0.63%).

**E10b, external benchmarks (ratios vs glibc `never`):**

| Config | GUPS | gapbs bfs / cc / pr | huge MiB (gapbs) | containers (gapbs) |
|---|---|---|---|---|
| glibc `always` | 1.54 | 0.91 / 0.74 / 0.65 | 4500 | |
| TCMalloc `never` | 0.96 | 0.92 / 0.95 / 1.01 | 0 | |
| TCMalloc `always` | 1.47 | **0.88 / 0.72 / 0.65** | 4544 | |
| TCMalloc `madvise` | 0.97 | 0.92 / 0.94 / 1.03 | 0 | |
| glibc `selective` | 1.53 | 2.00 / 1.19 / 0.71 | 4506 | 55 created |
| TCMalloc `selective` | 1.44 | **0.91 / 0.93** / 1.21 | 3994 | 4 adopted |

- **The THP gain does not depend on the allocator** for these large-array programs: `always` gives the same ratios with both.
- **This TCMalloc build does not ask for huge pages by itself:** `madvise` equals `never`.
- **TCMalloc removes the handler's BFS/CC penalty** (2.00 → 0.91, 1.19 → 0.93). glibc creates a fresh container (`mmap`) for each per-trial array. TCMalloc reuses its four reserved 1 GiB ranges, which were adopted once and are already populated, so later trials take no userfaultfd faults.
- **PageRank gets slower with TCMalloc + `selective`** (1.21×, 3.99 of 4.5 GiB huge). This is unexplained. A plausible cause is TCMalloc releasing freed spans back to the kernel inside the adopted ranges, which the handler then sees as new first touches. That was not checked.

### 13. Threads (E11)

**E11a, `pop_bench` (the interposer's micro-benchmark, [run_study.py](run_study.py) `e11`).**
- **Workload:** 1 GiB populated by 1/2/4/8 threads, then a 1 s steady phase.
- **Patterns:** dense, random, and sparse (4 pages per 2 MiB).
- **Modes:** `none` (4 KiB), `always`, `selective` (userfaultfd), `bpf`. 3 repetitions.
- **New measurement:** after population, `pop_bench` now records how much is already huge (`huge_at_pop_MiB`) and then waits until AnonHugePages stops growing (`settle_ms`).

| Pattern | Mode | Population µs/page at 1 / 2 / 4 / 8 threads | Speed-up at 8 threads | Huge at end of population (1 thread) | Settle ms | Steady ns/op |
|---|---|---|---|---|---|---|
| dense | none | 2.06 / 1.11 / 0.58 / 0.30 | 6.8× | 0 | 0 | 44.9 |
| dense | always | 1.71 / 0.55 / 0.27 / **0.15** | 11× | 1024 | 0 | 35.8 |
| dense | selective | 6.58 / 7.99 / 5.00 / **4.19** | **1.6×** | 1024 | 0 | 35.7 |
| dense | bpf | 4.11 / 1.69 / 0.87 / **0.42** | 9.8× | 840 | 159 | 36.2 |
| random | selective | 7.35 / 8.84 / 5.69 / 4.73 | 1.6× | **354** | **559** | 35.6 |
| random | bpf | 2.76 / 1.52 / 0.78 / 0.43 | 6.4× | 274 | 627 | 36.3 |
| random | always | 1.09 / 0.55 / 0.28 / 0.16 | 7.0× | 1024 | 0 | 35.5 |
| sparse | none | 2.51 / 1.18 / 0.71 / 0.66 | | 0 | 0 | 13.3 |
| sparse | always | **141.6** / 83.2 / 43.9 / 23.3 | | 1024 | 0 | **27.4** |
| sparse | selective | 9.42 / 9.20 / 7.04 / 6.02 | | 0 | 0 | 14.1 |
| sparse | bpf | 2.78 / 1.74 / 1.09 / 0.68 | | 0 | 0 | 13.8 |

- **The userfaultfd handler does not scale with threads.** Population improves only 1.6× from 1 to 8 threads, against 7–11× for the kernel. All faults are served by one handler thread. bpf scales like the kernel (9.8×), because each thread handles its own fault.
- **The promotion thread is bpf's bottleneck instead.** At 8 threads only 96 of 1,024 MiB is huge when population ends (`settle_ms` 674). Once settled, the steady state equals `always`.
- **This explains `selective`'s random-pattern result (finding 2, finding 14).** On the random pattern the regions reach the density threshold only near the end of population. With one thread, only 354 of 1,024 MiB is huge when population ends, and the rest takes another ~0.6 s. E1's steady phase starts immediately, so it measures half-promoted memory and the handler's promotion work. With the regions settled, `selective` random equals `always` (35.6 vs 35.5 ns/op).
- **Sparse:** both handlers correctly promote nothing, and their steady state equals 4 KiB. `always` costs 56× more per touched page at population (zeroing 2 MiB per touch) and is 2× **slower** in the steady state (27.4 vs 13.3 ns/op), which matches the sparse slowdown of finding 5 and finding 6.

**E11b, GAPBS with 1/2/4/8 threads** ([E11_SUMMARY.md](E11_SUMMARY.md), 36 runs, ratios vs `never` at the same thread count):

| Threads | bfs: always / selective | cc: always / selective | pr: always / selective | bfs: selective − always (s) |
|---|---|---|---|---|
| 1 | 0.92 / 1.10 | 0.69 / 0.76 | 0.68 / 0.67 | 0.22 |
| 2 | 0.92 / 1.37 | 0.70 / 0.87 | 0.66 / 0.67 | 0.29 |
| 4 | 0.92 / 1.59 | 0.70 / 0.97 | 0.67 / 0.71 | 0.23 |
| 8 | 0.90 / **1.99** | 0.71 / **1.19** | 0.65 / 0.71 | 0.20 |

- **`always`'s gain is independent of the thread count.**
- **`selective`'s overhead is a roughly constant ~0.2 s per BFS trial**, the serialized handler work for the per-trial arrays. It does not shrink as threads are added, so its relative cost grows from +10% at 1 thread to 2× at 8. At 1 thread `selective` CC (0.76) and PR (0.67) are as good as `always`. The single-threaded project benchmarks (E1–E7) therefore show the handler in its best light.

### 14. Is the policy within 5% of `always` with fewer huge pages?

The project's goal is "performance within 5% of always-THP, with fewer huge pages". [verdict.py](verdict.py) checks it on E1 and E2 (kernel 6.8): the steady-state ratio is `selective / always`, set against huge-page saving, end-to-end time and the collapse cost. Full tables are in [VERDICT_5PCT.md](VERDICT_5PCT.md) and [data/verdict_5pct.csv](data/verdict_5pct.csv).

| E1, 512 MiB | Steady sel/always | End-to-end sel/always | Huge-page saving | Verdict |
|---|---|---|---|---|
| sparse (chase / hash / matrix) | 0.42 / 0.54 / 0.86 | 0.09–0.13 | **100%** (6 vs 514 MiB RSS) | **meets the goal** |
| dense (chase / hash / matrix) | 0.99 / 1.01 / 0.99 | 2.1–4.7 | 0% | matches `always` |
| matrix phase | 1.01 | 6.3 | 0% | matches `always` |
| chase / hash phase | 1.11 / 1.20 | 4.7–6.9 | 0% | misses |
| random (chase / hash / matrix) | 2.41 / 2.60 / 1.21 | 2.5–7.0 | 0% | misses |

- **The goal is met where it matters most: sparse data.** The handler uses no huge pages and is *faster* than `always`, which wastes 2 MiB per touched page. On dense data it delivers the same steady state as `always`.
- **It never saves huge pages on dense, random or phase data.** Every region is eventually dense, so the decision rule promotes all of them. Phase only becomes sparse after population, which is `selective_reclaim`'s job (finding 8).
- **End-to-end it is within 5% only on sparse data (3 of 12).** The one-time cost is the collapse: about **1.1–1.3 ms per dense region** and 2.5–6.4 ms per random region (E2). That is paid on top of 4 KiB faults through the handler.
- **The random-pattern misses are a measurement-window effect, not lost coverage.** Promotions finish ~0.6 s after population (finding 13). A steady phase that starts after they settle would turn these into "matches `always`". The E1/E2 driver has no such wait; `--min-steady-ms` (finding 8) extends the steady phase but does not delay its start. E13 measures both timings and confirms it: random with the promotions drained is 1.34× vs `always`'s 1.38× (finding 17).
- **The new 256/64 thresholds do not change this table's verdicts** (E14, finding 18): still 3 of 12, with end-to-end on dense data down to 1.3–2.2×.

### 15. The newest kernel: 7.3.8 (K73)

**Why.** Six releases separate 6.17 from the current stable kernel (7.3.8, 2026-12-06). According to the KernelNewbies release notes (not checked against the source), several of them touch THP: a persistent huge zero folio (6.18), khugepaged scan changes (7.1), khugepaged collapse to mTHP sizes (7.2) and a new userfaultfd registration mode (7.3). No BPF fault hook has been merged, so bpf_fault cannot run there.

**What ran.** Mainline 7.3.8 built from the 6.17 config without bpf_fault (`~/benchmarks/pipeline9_k73_build.sh`), same machine, binaries and settings:
- E4, E3 and E1 tagged `k73`;
- the clean external configurations `never`, `always`, `madvise` + opt-in and the userfaultfd `selective` handler (K73ext, 60 runs, [K73ext_SUMMARY.md](K73ext_SUMMARY.md));
- the handler's `interpose_test` passed unchanged (0 failures).

The comparisons are in [KERNEL_K73_vs_K617_COMPARISON.md](KERNEL_K73_vs_K617_COMPARISON.md) (reference: K617 and E8perf, which has `perf` data on 6.17) and [KERNEL_K73_vs_K68_COMPARISON.md](KERNEL_K73_vs_K68_COMPARISON.md).

**7.3 vs 6.17: no change that matters.**

| config | fleetbench | gapbs | graphbench | gups | redis |
|---|---|---|---|---|---|
| `never` | 1.00 | 1.00 | 0.99 | 1.04 | 1.04 |
| `always` | 0.99 | 1.00 | 1.00 | 0.95 | 1.04 |
| `madvise` + opt-in | 1.02 | 0.99 | 1.00 | 1.00 | 0.97 |
| `selective` (userfaultfd) | 0.99 | 0.99 | 1.05 | 1.03 | 1.05 |

*Performance on 7.3 relative to 6.17 (> 1: 7.3 better), geomean over each benchmark's metrics, 3 repetitions each.*

- **External benchmarks:** all within ±5%, which is the noise level with 3 repetitions. Huge-page coverage is identical to the MiB. On the handler side, BFS is 3.13× `never` on 7.3 vs 3.09× on 6.17 and GraphSAGE algoreas 29.8× vs 31.8×. Collapses, backoffs and failed regions are the same within a few percent.
- **dTLB misses and page faults:** identical (ratio 0.98–1.02) on GUPS, GraphSAGE, fleetbench and Redis. GAPBS's whole-process dTLB miss rate varies 0.04–13% between repetitions of the *same* configuration on both kernels, while its run times stay stable. We investigated it on 7.3 (PageRank under `always`, 5–8 runs per test):
  - **Not a `perf` artefact:** attaching to the PID (the harness) and launching under `perf` count the same 45.6 G loads, and both show the spread (0.9–6.9% misses).
  - **The extra misses are 4 KiB page walks** (`dtlb_load_misses.walk_completed_4k`: 0 to 764 M per run; 2 MiB walks ≤ 4 M). They cost 0.01–3.7% of cycles, so a run with many of them is only ~1% slower (3.63 → 3.68 s per trial).
  - **The guest's own mappings do not change:** every run has the same VMAs, the same alignment and the same ~6 MiB of 4 KiB-backed anonymous memory; 4,500 of 4,507 MiB are 2 MiB pages.
  - **Explanation: the host is a KVM guest.** With EPT the TLB caches the combined guest→host translation, whose size is the smaller of the guest page and the host page. Where the hypervisor backs guest-physical memory with 4 KiB pages, a guest 2 MiB page still produces 4 KiB TLB entries. Which guest-physical memory GAPBS gets changes from run to run, and so does the walk count. `never` (all 4 KiB anyway) is stable, as this predicts. The host side cannot be inspected from the guest, so this is the explanation consistent with every observation, not a direct measurement.
  - The GAPBS dTLB column is therefore not used; its run times are.
- **Project workloads:** steady state is within the same-kernel noise band (geomean 0.95–1.04). Population (first touch, which includes page zeroing) is **3–10% faster** on 7.3 for every mTHP size and under `always` (E4 2 MiB: 0.90, E1 `always`: 0.91). That is just outside the noise band (0.97–1.02).
- **khugepaged (E3):** identical. Each configuration reaches the same coverage, and the total `thp_collapse_alloc` is 23,070 vs 23,065. 7.2's mTHP collapse only applies when smaller sizes are enabled for khugepaged; E3 uses 2 MiB only, so it was not exercised.
- **Phase-pattern outliers (3.5× either way):** E3 matrix · phase is bimodal on all three kernels and every policy, including `disabled` (~570 or ~2,030 ns/op per sample; 11/48 samples slow on 6.8, 22/48 on 6.17 and 7.3). It is a measurement artifact of that pattern, not a kernel effect. Finding 10's "3.5× slower" is corrected accordingly.

**The kernel changes that matter happened between 6.8 and 6.17, and 7.3 keeps them:**
- **Faster baselines.** 7.3 vs 6.8 shows the same gains as 6.17 vs 6.8: GUPS 1.15–1.22, Redis 1.03–1.14, GAPBS 1.04–1.10, with `never` included. These are general kernel improvements, not THP-specific.
- **`use_zero_page` no longer splits.** On 6.8, `hash`'s read-then-write split the huge zero page into 4 KiB pages (25,646 `thp_split_pmd`). On 6.17 and 7.3 the write fault allocates a fresh THP (223–261 splits, twice the THP fault allocations). A direct test on 7.3 confirms it: 32 reads of 2 MiB-aligned pages under `MADV_HUGEPAGE` map the huge zero page (0 kB AnonHugePages), and the following 32 writes allocate 32 THPs with 0 splits. Consequences:

| E1 hash · `always` · `use_zero_page=1` | dense | random | phase | sparse |
|---|---|---|---|---|
| 6.8 steady ns/op (huge MiB) | 76.1 (0) | 86.7 (0) | 78.8 (0) | **27.9** (0) |
| 6.17 | 52.2 (512) | 55.6 (512) | 73.9 (512) | 53.1 (512) |
| 7.3 | 52.3 (512) | 55.4 (512) | 72.8 (512) | 52.2 (512) |

  - The dense/random penalty of `=1` is gone: −31% and −36% steady time.
  - The sparse win is gone too: sparse read-first data is now zeroed and backed by 2 MiB like `use_zero_page=0`. On these kernels `use_zero_page` no longer protects read-mostly sparse data from bloat.
  - The upstream change is the THP-on-huge-zero-page write fault work (merged after 6.8; we did not bisect the exact release).

**What this means for the handler.** Nothing in 6.18–7.3 replaces it: there is still no upstream fault hook and no density-based promotion in the kernel. 7.3's userfaultfd `RWP` mode could replace the interposer's `PROT_NONE`-based sampling for `selective_reclaim` (finding 8), but that was not tried. All conclusions of findings 9–14 hold on 7.3.

### 16. khugepaged collapse to mTHP sizes on 7.3 (E12)

**Why.** Linux 7.2 lets khugepaged collapse anonymous memory into mTHP sizes, not only 2 MiB. That is the kernel's closest built-in answer to the handler's sparse case: promote a partly used region at a smaller granularity, so TLB reach improves without filling the untouched parts. E3 (2 MiB only) could not show it.

**Setup.** As E3's fast configuration (scan every 100 ms, 65,536 pages per scan, 3 s window), matrix and chase, 512 MiB, 3 passes. The `khugepaged` policy populates with 4 KiB pages, then calls `MADV_HUGEPAGE`. Exactly one mTHP size is set to `madvise` and 2 MiB to `never`, plus three references: 2 MiB only, 64 kB with `max_ptes_none=0`, and 64 kB + 2 MiB.
- The driver must run in `observe` mode, as E4 does. Managed mode resets every mTHP size to `never` and 2 MiB to `inherit` before each sample. A first E12 run made that mistake and measured 2 MiB in all 7 configurations; it is kept in `results_superseded/` and not used.
- `AnonHugePages` (`anon_huge_kib`) counts 2 MiB pages only. Coverage at smaller sizes comes from the per-size counters (`hugepages-<N>kB/stats`), which `run_study.py` now records as `mthp_<N>kB_*`.

**Results** (median; RSS in MiB after the 3 s window; steady ns/op; `disabled` = no huge pages):

| config | sparse RSS | partial RSS | dense matrix | dense chase | sparse chase |
|---|---|---|---|---|---|
| `disabled` | 5 | 258 | 604–621 | 110–114 | 46–59 |
| 16 kB | 17 | 258 | 709 | 122 | 50 |
| 64 kB | 65 | 258 | 716 | 114 | 107 |
| 64 kB, `max_ptes_none=0` | **5** | 258 | 715 | 113 | 40 |
| 256 kB | 257 | 258 | 637 | 129 | 107 |
| 1 MiB | 513 | 258 | 622 | 108 | 135 |
| 2 MiB only | 513 | 514 | **607** | **98** | 100 |
| 64 kB + 2 MiB | 513 | 514 | 608 | 93 | 98 |

- **Collapse to mTHP works and bounds the bloat.** With `max_ptes_none=511` khugepaged fills only the touched mTHP-sized blocks. Sparse RSS therefore grows with the size (5 → 17 → 65 → 257 → 513 MiB), and `partial` data (first half of every region) is not inflated at all below 2 MiB, where 2 MiB doubles it. `max_ptes_none=0` collapses only fully used blocks: no bloat, only dense data is collapsed. A direct probe (64 MiB, every 2nd page touched) shows the same rule: 511 collapses it (RSS ×1.7), 0 and 7 leave it alone.
- **No speedup on this CPU.** Below 2 MiB the TLB still holds one 4 KiB entry per page on Intel, which has no PTE coalescing (as E4 showed for fault-time mTHP). Only 2 MiB gives the chase speedup (110 → 98 ns/op).
- **khugepaged keeps retrying the collapse of mTHP folios it already made.** (Stand-alone write-up with reproducer: [MTHP_KHUGEPAGED_RETRY.md](MTHP_KHUGEPAGED_RETRY.md).) On a 512 MiB fully collapsed 64 kB region, `nr_anon` stays at 8,192 folios while `collapse_alloc` grows by ~22,000/s for as long as the region lives (225,280 in 10 s), and khugepaged uses ~44% of a CPU. With 2 MiB it collapses 256 pages once and stops (0.3 s CPU in total). The 7.3.8 source (`mm/khugepaged.c`) explains it:
  - `collapse_scan_pmd()` marks every present PTE in its bitmap, whatever the size of the folio behind it, so a range already mapped by 64 kB folios looks fully populated. `mthp_collapse()` then calls `collapse_huge_page()` for every 64 kB block, on every scan. Only the PMD case has an early exit (`SCAN_PMD_MAPPED`).
  - `collapse_huge_page()` does the expensive steps first: it allocates and memcg-charges a new folio (counted as `collapse_alloc`), takes `mmap_lock` for writing, and unmaps the whole PTE table with `pmdp_collapse_flush()`, flushing the TLB for the 2 MiB range.
  - Only then does `__collapse_huge_page_isolate()` find `folio_order(folio) >= order` (line 759) and return `SCAN_PTE_MAPPED_HUGEPAGE`. The table is put back and the new folio is freed. Nothing is copied, so the data is never wrong; the cost is wasted CPU, `mmap_lock` write holds and repeated TLB flushes of ranges the program is using.
  - That fits the dense slowdown at 16–64 kB (matrix +17%) and the inflated E12 counters (1.2 M `collapse_alloc` for 64 kB, vs ~0.2 M folios). The link to the slowdown is an inference: we did not measure TLB shootdowns directly.
  - **Known upstream?** Partly. The code itself has a `TODO` at that check, and the mTHP-collapse review threads discuss skipping folios that are already at or above the target order (an RFC "khugepaged: skip collapsing mTHP to smaller orders"; "avoid unnecessary mTHP collapse attempts" in v12 of Nico Pache's series; a shmem mTHP RFC that skips folios above the highest enabled order on rescan). We found no report of this exact endless-retry cost on 7.2/7.3. The fix would be to treat a PTE range already mapped by a folio of order ≥ the candidate order as done during the scan, before allocating.
  - Our measurement uses an aggressive scan rate (100 ms, 65,536 pages). At the defaults (10 s, 4,096 pages) the attempts would be about 1,600× rarer, but they never stop while the region lives.
- **If 2 MiB is enabled as well, 2 MiB wins.** khugepaged tries the largest enabled size first, so `64 kB + 2 MiB` behaves exactly like 2 MiB only, bloat included. Using mTHP collapse to bound sparse bloat therefore means giving up 2 MiB collapse for that VMA.
- **Phase pattern:** bimodal as in finding 15 (~580 or ~2,030 ns/op per sample), not interpreted.

**What this means for the project.** mTHP collapse is a built-in "promote at the granularity that is actually used". On sparse data it beats 2 MiB on memory (65 vs 513 MiB) with no special handler. On Intel it brings no translation benefit, though, and the re-collapse churn costs CPU and steady-state time. The handler's density rule (2 MiB only where ≥ 75% is used) still gives the better trade-off on this machine. On CPUs that coalesce contiguous PTEs (AMD, arm64 contiguous bit), a mixed policy could change the picture: mTHP for partly used regions, 2 MiB for dense ones. That was not tested.

### 17. Promotion-threshold sweep (E13, kernel 6.8)

**Setup.** The `promo_threshold_sweep` package builds a private copy of the project's handler with one patch: a threshold of 0 disables that trigger.
- **Workloads and size:** chase and matrix on 64 regions (128 MiB), 20 iterations, 5 repetitions.
- **Patterns:**
  - `dense`, `random` (all 512 pages in a random order across all regions) and `phase`;
  - `sparse` (4 pages per region);
  - `contiguous` (the first *p* pages of each region) and `scattered` (*p* evenly spaced pages), for *p* = 64 / 128 / 256 / 384.
- **Trigger modes:**
  - `density` (promote at ≥ *d* touched pages);
  - `run` (promote at a contiguous run ≥ *r*);
  - `both` (whichever fires first).
- **Thresholds:** *d*, *r* ∈ {64, 128, 256, 384, 512}, plus 1/1.
- **Two timings:**
  - `overlap`: the steady phase starts right after population, while promotions may still be running;
  - `settled`: the handler's queue is drained first.
- **Host settings:** written per sample by the managed driver (`defrag=always`, `use_zero_page=0`).
- **Baselines:** `disabled` and `always`. The `khugepaged` reference was a separate run with fast scanning (100 ms / 65,536 pages, `max_ptes_none=511`) and a 3 s wait. Its knobs were restored afterwards.
- **Speedup:** steady time of `disabled` / steady time of the policy, from medians. Typical noise (MAD/median) is 1.5% on chase and 0.7% on matrix; data in [data/E13_promo_sweep_summary.csv](data/E13_promo_sweep_summary.csv) and [data/E13_promo_sweep_khugepaged_summary.csv](data/E13_promo_sweep_khugepaged_summary.csv).

| chase, steady speedup vs 4 KiB (overlap / settled) | `always` | khugepaged | default 384/256 | both 256/64 | RSS 4 KiB / default / 256/64 / `always` (MiB) |
|---|---|---|---|---|---|
| dense | 1.36 / 1.30 | 1.26 | 1.31 / 1.22 | 1.36 / 1.24 | 128 / 128 / 128 / 128 |
| random | 1.44 / 1.38 | 1.35 | **0.63** / 1.34 | **0.82** / 1.34 | 128 / 128 / 128 / 128 |
| contiguous 64 | 1.45 / 1.45 | 1.52 | 0.94 / 0.94 | 1.25 / 1.37 | 16 / 16 / 128 / 128 |
| contiguous 256 | 1.28 / 1.35 | 1.21 | 1.24 / 1.29 | 1.32 / 1.36 | 64 / 128 / 128 / 128 |
| scattered 64 | **0.50** / 0.50 | 0.53 | 0.95 / 0.97 | 0.98 / 0.95 | 16 / 16 / 16 / 128 |
| scattered 128 | **0.66** / 0.64 | 0.65 | 1.00 / 0.95 | 1.00 / 0.99 | 32 / 32 / 32 / 128 |
| scattered 384 | 1.36 / 1.37 | 1.30 | 1.31 / 1.32 | 1.31 / 1.34 | 96 / 128 / 128 / 128 |
| sparse (4 pages) | **0.41** / 0.42 | 0.68 | 0.96 / 0.93 | 0.86 / 0.90 | 1 / 1 / 1 / 128 |
| **geometric mean, 24 cases** | 1.04 | 1.09 (12 cases) | 1.06 | **1.15** | total 1,602 / 1,858 / 2,402 / 3,072 |

![E13 threshold trade-off](plots/E13_threshold_tradeoff_chase.png)
![E13 patterns](plots/E13_patterns_chase.png)

- **The thresholds behave exactly as defined.** A region is promoted as soon as it has ≥ *d* touched pages (every pattern) or a run ≥ *r* (contiguous only: `scattered` never forms a run, so the `run` trigger alone never promotes it).
- **The default 384/256 is too conservative for chase.** It misses `contiguous` 64–128, where a huge page pays even though only 12–25% of it is used (1.25–1.45× with `always`). Density 256 with run 64 catches those through the run trigger and keeps 128 MiB of huge pages off the `scattered` 64–128 and `sparse` cases. It is the best configuration in this sweep (1.15× vs 1.04× for `always` and 1.06× for the default). 1/1 (promote on first touch, finding 11) is the worst (0.85×).
- **Where selective beats `always` and khugepaged:** sparse and low-density scattered data. Both kernel policies turn every touched region into a huge page there, and chase gets **2× slower**. We think this is cache-set conflicts, not TLB: the workload touches each selected page at offset 0, so inside a 2 MiB page the touched lines share their low physical address bits and compete for a few cache sets; with 4 KiB pages they land on random frames. This is not verified (no cache counters per set), but it fits `contiguous` (same density, adjacent pages) gaining 1.45× under `always` while `scattered` loses 2×. It probably explains the sparse chase slowdown of finding 1 as well.
- **Matrix is insensitive to every policy** (all within ±5% except `phase`, where selective is 9–15% slower than `always`, not investigated). Selective's only gain on matrix is memory.
- **`phase` is not interpreted:** the `disabled` baseline alone differs between the two timings (10.9 vs 14.1 ns/op), the same bimodal behaviour as in finding 15.
- **The `random` loss is a promotion burst, not a bad decision.**
  - **Cause.** In `random`, every region fills at the same rate, so all 64 regions cross the threshold within a few percent of the population time. For 256, the per-region count at half population is 256 ± 11. They are all queued at once, and the single promotion thread runs `MADV_COLLAPSE` serially, ~2 ms each.
  - **Evidence.** At the start of the steady phase 30 (256/64) to 43 (384/256) of 64 regions are still queued. Only 33–55% of the memory is huge, and the steady phase (86 ms) runs alongside 127 ms of collapse work: 131 ns/op vs 108 for 4 KiB.
  - **Settled mode.** With the queue drained, random gets 1.34–1.37×, the same as `always` (1.38×).
  - **Break-even.** It is a measurement-window effect, as finding 14 suspected. From these medians, the burst costs ~15 ms more than 4 KiB and then saves 32 ns/op, so it pays back after ~0.5 M more accesses. That is 0.7 of the sweep's 655 k-access steady phase, so a steady phase 1.7× as long would already break even.
  - **Population cost.** It stays 4–5× slower than `always` (212 vs 44 ms), because every first touch still goes through userfaultfd.

**What this means for the project.** Lower the default thresholds to about 256/64 for TLB-bound workloads; this is now done (see below). Do *not* special-case random access by disabling the policy, since it is one of the patterns that gains most once promoted. The problem is the burst. A long-running program would not notice it at all.

**New defaults.** 256/64 is now the default in `src/thp_handler.c`, `config.default.json` / `config.local.json`, the interposer (`THP_*` env defaults) and the bpf backend. `run_study.py` and `run_external.py` pin the old 384/256 so that E1–E12 re-runs still reproduce this report. All `make evaluation-correctness` samples pass with the new handler.

**Burst-aware promotion prototype (E13b, 1,800 samples, 2026-12-10).**
- **What was added:** two options in `src/thp_handler.c`, both off by default.
  - **Interleaving detector with early promotion:** over windows of 64 first touches, the detector counts how often the faulting region changes. If more than half of them do, the fill is "interleaved", and `THP_BURST_EARLY_PERCENT` lowers the density threshold to that percentage for as long as the fill stays interleaved.
  - **`THP_PROMOTION_CPU`:** pins the promotion thread to another CPU.
- **Sweep changes:** the sweep gained the options `--early-pct` / `--promotion-cpu`, variants, and a `random_scattered` pattern (the scattered layout filled in random order). This pattern is the false-positive case: an interleaved fill that never becomes dense.
- **Run:** thresholds 256/64, 5 repetitions; data in [data/E13b_burst_prototype_summary.csv](data/E13b_burst_prototype_summary.csv).

| chase, overlap (settled) | `always` | 256/64 | + early 50% | + promotion CPU 4 | + both |
|---|---|---|---|---|---|
| random | 1.44 | 0.83 (1.40) | 0.93 (1.39) | 1.24 (1.40) | **1.31** (1.40) |
| random_scattered 384 | 1.39 | 0.64 (1.37) | 0.75 (1.37) | 1.01 (1.38) | 1.17 (1.37) |
| random_scattered 128 | 0.70 | **1.03** (1.01) | **0.43** (0.68), RSS 32 → 128 MiB | 0.97 (1.01) | 0.48 (0.70) |
| dense | 1.35 | 1.33 (1.32) | 1.34 (1.32) | **1.05** (1.07), 58 of 64 regions fail | 1.05 (1.07) |
| contiguous 384 | 1.39 | 1.30 (1.33) | 1.31 (1.32) | **1.05** (1.06) | 1.11 (1.12) |
| geometric mean, all 30 chase cases | 1.03 | **1.12** | 1.09 | 1.11 | 1.08 |

![E13b burst variants](plots/E13b_burst_variants_chase.png)

- **Early promotion helps random, but the detector cannot tell dense from sparse.**
  - **Gain on random:** promotions start halfway through population, the backlog shrinks (29 → 22 regions pending) and unregistered regions stop paying the userfaultfd round trip. Population drops 214 → 162 ms, the whole sample 300 → 242 ms, and steady state goes from 0.83 to 0.93.
  - **The cost:** an interleaved fill looks the same whether it will end dense or sparse. In `random_scattered` 128 every region reaches 128 = 50% of 256 and is promoted. RSS grows 4× and chase runs at 0.43×: exactly the bloat and cache penalty the policy exists to avoid.
  - **Verdict:** not worth enabling as it stands.
- **The overlap loss is mostly the shared CPU.** The harness pins each sample to one CPU, so the promotion thread's collapse work is taken directly from the workload. On another CPU, random overlap goes from 0.83 to 1.24, or 1.31 with early promotion, close to `always` (1.44).
- **But promotion on another CPU breaks sequential fills.**
  - **What fails:** `MADV_COLLAPSE` now runs while the application is populating, and unregistering the next region concurrently. It returns `EAGAIN`, the 3 retries run out and the region is left at 4 KiB. Dense: 58 of 64 regions fail, steady 1.33 → 1.05.
  - **Why it never showed before:** on one CPU the application is blocked while the collapse runs, so the race does not occur.
  - **Relevance:** it matters for any real multi-threaded or unpinned program (E11), not just for this prototype.
- **The new defaults reproduce:** 256/64 without the prototype gives 1.12× on chase vs 1.03× for `always` in this independent run (E13: 1.15× vs 1.04×).

**E13c: EAGAIN requeue and the reclaim shrink rule (offline pipeline, 2026-12-10).**
- **Changes in `src/thp_handler.c`:**
  - **Requeue:** a collapse that still fails with `EAGAIN` after its immediate retries goes back on the queue, up to `THP_COLLAPSE_REQUEUES` = 8 times, with a 1 → 64 ms backoff. Regions waiting out their backoff do not block regions that are ready.
  - **Shrink rule:** `selective_reclaim` now shrinks a region only if it would no longer be promoted: ≥ 256 all-zero subpages *and* fewer non-zero subpages than the density threshold *and* no non-zero run as long as the run threshold.
- **Run:** [pipeline_e13c.sh](pipeline_e13c.sh) builds everything and runs the correctness suite (all `ok`). It then runs a 1,800-sample sweep (requeue on/off × promotion thread on the same or its own CPU) and 600 reclaim samples (`run_study.py E13c`: 384/256 and 256/64, the E7 setup). Last, [summarize_e13c.py](summarize_e13c.py) writes [E13c_SUMMARY.md](E13c_SUMMARY.md). All samples `ok`; host settings and swap were restored. Data: [data/E13c_requeue_sweep_summary.csv](data/E13c_requeue_sweep_summary.csv); figures from [plot_e13.py](plot_e13.py).

![E13c requeue](plots/E13c_requeue_chase.png)

- **Requeue fixes the failed collapses on a second CPU.** With the promotion thread on its own CPU and no requeue, 295 regions fail in total across the chase cases. Dense keeps 23% huge pages (1.07×) and contiguous 384 keeps 23% (1.08×). With requeue no region fails, coverage is back to 100%, and the speedups are 1.26× and 1.27×.
  - The cost is a few ms of backoff per retried region, during population.
  - On the application's own CPU no collapse ever returns `EAGAIN`, so requeue changes nothing there.
- **Own CPU + requeue is the best combination on chase:** a geometric mean of 1.17× over all 30 cases, against 1.09× on one CPU and 1.03× for `always`. Random measured while promotions run reaches 1.23×, against 0.83× on one CPU.
  - Dense and contiguous stay 2–5% below the single-CPU runs (1.26 vs 1.31). The promotion thread now competes with population, and the retries leave some regions at 4 KiB pages for a few ms longer.
  - Matrix: all variants within ±1%.
- **One noisy cell:** chase contiguous 64 with the steady phase overlapping promotion reads 0.60× on one CPU with requeue. Its repetitions split between 30 and 67–75 ns/op, with 0 requeues and the same ~19 promotions still queued as the no-requeue run (1.29×). That is the promotion backlog's timing, not requeue.

![E13c reclaim](plots/E13c_reclaim_rule_chase.png)

- **The shrink rule now matches the promotion rule.**
  - **`partial` (first half of every region) is no longer shrunk:** 0–1 regions (median) instead of 256. It keeps its huge pages: 512 MiB at 384/256 as well as 256/64, where E7 shrank it to 256 MiB of 4 KiB pages.
  - **Dense, random and sparse:** unchanged, nothing is shrunk.
  - **`phase`:** cold regions are still paged out (512 → 2 MiB); the shrink rule does not touch that path.
- **But keeping the huge pages does not make `selective_reclaim` faster.** On `partial`, chase is 99.6 (384/256) and 92.2 ns/op (256/64), against 86.7 for plain `selective`. On `dense` it is 111.8 / 98.8 vs 90.9, and matrix dense is 789 / 669 vs 603.
  - **Likely cause:** the access sampling every promoted region goes through (an `mprotect` to `PROT_NONE` and a SIGSEGV each epoch), not the shrink. It was already in E7 (dense 110.7 vs 92.0).
  - **Side effect:** under the old rule, a shrunk region left the promoted set and stopped being sampled. That is why the old rule looked free on `partial` (matrix 610 vs 609 ns/op).
  - **Unexplained:** with the new rule, reclaim at 256/64 costs less than at 384/256 on every workload (chase dense 98.8 vs 111.8). Both promote every region; we have not found why.
- **Net effect.**
  - **Data that is only half used:** the old rule was the better deal, saving half the memory at no extra cost. The new rule follows the promotion policy and keeps the memory, but pays the sampling overhead.
  - **Next step:** make sampling cheaper (sample a fraction of regions per epoch, or use the accessed bits from `/proc/self/pagemap` / idle page tracking instead of `PROT_NONE`). Or give regions that only qualify through their run a separate, cheaper shrink check.

### 18. The new 256/64 thresholds on E1's synthetic setup and E6's external programs (E14, kernel 6.8)

E13 chose 256/64 on two workloads at 128 MiB. E14 re-runs the two sets the 5% verdict (finding 14) and the external results (finding 9) are based on, with 384/256 and 256/64 measured **on the same boot**. [pipeline_e14.sh](pipeline_e14.sh) builds everything and runs the correctness suite (all `ok`). It then runs `run_study.py E14` (E1's setup: matrix / chase / hash × dense / sparse / random / phase, 512 MiB, `defrag=always`, `use_zero_page=0`; 180 samples at 256/64 for `disabled` / `always` / `selective`, plus 60 for `selective` at 384/256) and `run_external.py` with `E6_SET=newpol` (GUPS, GAPBS, Redis, fleetbench and GraphSAGE on clean memory: `never`, `always`, and the interposer's `selective` at both thresholds; 60 runs, 3 repetitions). All samples and runs are `ok`, and the host settings were restored. [summarize_e14.py](summarize_e14.py) writes [E14_COMPARISON.md](E14_COMPARISON.md), [data/E14_synthetic_verdict.csv](data/E14_synthetic_verdict.csv) and [data/E14_external_headline.csv](data/E14_external_headline.csv).

**Synthetic (E1 setup), `selective / always` of the medians:**

| | Steady 384/256 | Steady 256/64 | End-to-end 384/256 | End-to-end 256/64 |
|---|---|---|---|---|
| dense (chase / hash / matrix) | 1.02 / 1.01 / 1.00 | 1.01 / 1.01 / 1.00 | 5.21 / 4.26 / 2.09 | **2.22 / 2.10 / 1.32** |
| phase (chase / hash / matrix) | 0.86 / 0.98 / 1.01 | 1.02 / 1.06 / 1.00 | 8.22 / 4.81 / 6.34 | **3.14 / 2.18 / 2.59** |
| random (chase / hash / matrix) | 2.50 / 2.39 / 1.23 | 2.37 / **1.51** / 1.16 | 7.05 / 4.79 / 2.52 | 5.46 / 3.71 / 2.10 |
| sparse (chase / hash / matrix) | 0.40 / 0.54 / 0.86 | 0.39 / 0.57 / 0.86 | 0.10 / 0.11 / 0.13 | 0.10 / 0.11 / 0.13 |

- **The verdict does not change: 3 of 12 meet the goal (the sparse rows) and 3 of 12 are within 5% end to end**, at both thresholds. No pattern saves huge pages except sparse (100%).
- **The one-time cost about halves on dense and phase data** (end-to-end 2.1–8.2× → 1.3–3.1× of `always`). The region is promoted after 256 or a 64-page run instead of 384 handled faults, so fewer 4 KiB faults go through userfaultfd before the collapse. It is still far from 5%.
- **Random improves only on hash** (steady 2.39 → 1.51); chase and matrix stay within noise. The burst of promotions (finding 17) is still there.
- **hash / phase moves from "matches" to "misses" (1.06) but this is noise:** its samples span 66–101 ns/op at both thresholds.
- **384/256 reproduces E1** on this boot (largest differences on the phase rows, which are 3–20 ms runs; see Limitations).

**External programs (E6 setup), speedup vs `clean__never`, geometric mean of each program's headline metrics (> 1: faster):**

| Program | `always` | `selective` 384/256 | `selective` 256/64 | E6 (other boot): `always` / `selective` |
|---|---|---|---|---|
| GUPS (update time) | 1.62 | 1.61 | **1.66** | 1.44 / 1.62 |
| fleetbench (CPU time, all benchmarks) | 1.13 | 1.08 | 1.07 | 1.11 / 1.07 |
| Redis (GET / SET / LRANGE / LPUSH rps) | 1.12 | 0.98 | **1.06** | 1.04 / 0.92 |
| GAPBS (BFS / PR / CC trial time) | 1.35 | 0.64 | **0.87** | 1.27 / 0.65 |
| GraphSAGE (epoch time) | 1.17 | 0.06 | **0.10** | 1.21 / 0.06 |

- **256/64 cuts the handler's cost where it was worst:** GAPBS BFS 0.59 → 0.36 s per trial (`never` 0.19 s), GraphSAGE epochs 32–41 → 22–24 s, Redis LPUSH 70k → 93k requests/s. Redis is now faster than 4 KiB pages overall. GUPS and fleetbench are unchanged.
- **The ranking does not change.** GraphSAGE is still ~10× slower than 4 KiB pages and GAPBS 13% slower, while `always` is 17% and 35% faster. Their cost is the number of containers and faults the interposer handles (GraphSAGE: 5,150 containers, ~47,000 promoted regions), not where the threshold sits. Huge-page coverage is the same at both thresholds (within 3%), and no region failed.
- **384/256 reproduces E6** within the usual between-boot spread (largest: GUPS `always` 1.44 → 1.62, Redis `always` 1.04 → 1.12).

**What this means:** 256/64 is the better default on every set measured, and it never makes a result worse beyond noise. But it does not change any conclusion: the 5% goal is still met only on sparse data, and the userfaultfd handler is still too slow for allocation-heavy programs (findings 9–11).

## Limitations / caveats

- **Fragmentation is synthetic:** E1–E4 ran on an unfragmented host, so `khugepaged/defrag` was never stressed. E5 covers the THP `defrag` knob with a synthetic, worst-case pattern (every other 4 KiB page held, all of it movable, proactive compaction off). Real fragmentation also involves unmovable kernel allocations, which compaction cannot undo, so real hosts can be worse for the compaction modes.
- **dTLB counters are partial:** they count user-space reads on the main thread only (`perf_scope` in the C code). `perf_event_paranoid` was 2 during the run and restored to 4 afterwards.
- **Short sparse and phase runs are noisy:** their total runtime is 3–20 ms, so a single ~10 ms stall dominates. The ratios therefore use runtime-weighted sums or medians.
- **E6 has 3 repetitions per configuration** and one machine. Differences under ~5% (most mTHP results, `use_zero_page`) are within noise. The interposer measures the handler on programs it was not written for: it shows the cost of per-allocation containers, not the best possible integration.
- **Single-core pinned runs (E1–E7):** the project benchmarks are single-threaded. E11 (finding 13) adds 1–8 threads for `pop_bench` and GAPBS, but contention on `mmap_lock` and khugepaged was not measured directly.
- **Three kernels:** E1–E7 and E6 ran on 6.8; E8–E11 on 6.17 (bpf_fault); K73 on 7.3.8. Absolute values differ by 0–22% between 6.8 and the newer two (K617, finding 10; finding 15), and 6.8's `use_zero_page` behaviour differs, so cross-kernel numbers are not compared directly. 6.17 and 7.3 agree within noise.
- **No whole-process `perf` data in E8–E11** (Ubuntu's `perf` wrapper refused the custom kernel; fixed in the harness afterwards, finding 10): those runs have no dTLB/page-fault columns. E8perf and K73ext have them. The C workloads' own counters (E10a, E11 runs of `evaluation`) are unaffected.
- **`perf` scope differs by kernel:** on 6.8 the events were counted in user space only (`:u`). The 6.8 `perf` binary on 6.17/7.3 counts user + kernel. dTLB miss rates are therefore compared only within 6.17/7.3, never against 6.8. GAPBS's whole-process dTLB rate is unstable between repetitions on 6.17/7.3 (0.04–13%) and is not used.
- **The machine is a KVM guest** (16 vCPU, QEMU i440FX). Every TLB benefit of guest huge pages also depends on how the hypervisor backs that memory, which we cannot see or control. This is the most likely cause of the GAPBS dTLB spread (finding 15); all other TLB numbers were stable across repetitions, but absolute dTLB gains on bare metal could be larger.
- **The threshold sweep (E13) is narrow:** two synthetic workloads on 128 MiB, one kernel (6.8). E14 (finding 18) re-checked 256/64 on E1's setup and the five external programs, on 6.8 only. Its chase pattern touches pages at offset 0 only, which may exaggerate the cache-conflict penalty of huge pages on sparse data (finding 17).

## Changes made to the project

1. `scripts/evaluation/driver.py`: `sudo -v` asks for a password on this host despite `NOPASSWD` (`verifypw`), so the driver now tries `sudo -n true` first.
2. `scripts/evaluation/environment.py`: **bug fix.** The supervisor wrote `defrag` and `use_zero_page` but never journaled or restored them, and a run left `use_zero_page=1` behind. Both are now journaled and restored.
3. **`selective_reclaim` policy (finding 8):**
   - `src/thp_handler.c/.h`: reclaim thread, SIGSEGV access sampling, zero shrink, demotion and re-promotion.
   - `src/thp_container.c/.h`: new policy enum, region guard and reclaim fields, `THP_POLICY_TRACKED()`.
   - `src/commons.c/.h`: optional `reclaim_*` config keys.
   - `src/evaluation/evaluation.c/.h`: policy parsing, `partial` pattern, `--min-steady-ms`, new JSON fields.
   - `scripts/evaluation/driver.py` + `environment.py`: new policy and pattern names. Both are opt-in, so the default sweep is unchanged.
   - `config.default.json` / `config.local.json`: the new keys.
4. **E6 interposer (finding 9):** new `src/interpose/` (`thp_interpose.c`, `gen_container.py`, `Makefile`, `interpose_test.c`). It builds its own patched copy of `thp_container.c` under `build/interpose/`; the project's sources are unchanged. Also new: `thp_study/run_external.py` and `summarize_e6.py`.
5. **bpf_fault backend (finding 10):** `src/interpose/bpf/` (BPF program, `thp_bpf_backend.c`, `pop_bench.c` with the `settle_max_ms` option), built as `libthp_interpose_bpf.so`; `thp_interpose.c` gained the 6.17 `MADV_COLLAPSE` EAGAIN backoff, the `mremap` VMA-merge retry and the constructor-time BPF load (`thp_bpf_preload()`, fixes the TCMalloc deadlock). Install notes: [BPF_FAULT_INSTALL_NOTES.md](BPF_FAULT_INSTALL_NOTES.md).
6. **Harness for E8–E14:** `run_external.py` gained per-config `env` (thresholds), `allocator` (TCMalloc via `LD_PRELOAD`), `gapbs_threads`, the sets `bpf617`/`eager617`/`alloc617`/`threads617`, and a working `perf` fallback; `summarize_e6.py` gained the TLB/fault/RSS tables and the `E6_BASE` / `E6_REF` options (baselines from another experiment); `run_study.py` gained `E10`/`E11`/`E12` (E12 in observe mode, per-size mTHP counters recorded as `mthp_<N>kB_*`); the `k73` set (finding 15); new `compare_kernels.py` (any two kernel tags: `compare_kernels.py [tag label [ref_tag ref_label [ext_new ext_ref]]]`), `verdict.py`, [EXTERNAL_HANDLER_HOWTO.md](EXTERNAL_HANDLER_HOWTO.md). TCMalloc shared library built from fleetbench's copy (`~/benchmarks/fleetbench/thp_tcmalloc_so/BUILD`).
7. **E13 (`../promo_threshold_sweep`, finding 17):** `config.local.json` (`source_root`); `scripts/driver.py` sends the full managed-supervisor message (`defrag_scheme`, `use_zero_page`, `shrink_underused`, `enable_userfaultfd`), tries `sudo -n true` before `sudo -v`, and gained `--references-only`; new `scripts/run_khugepaged_reference.sh` (sets and restores the khugepaged knobs). The original driver is backed up outside the package. For E13b:
   - **sweep package:** `--variants`, `--promotion-cpu`, `--reference-thresholds`, `--no-grid`, the `random_scattered` pattern in `src/sweep.c`, and `variant` / `early_promotions` in `analyse.py`. `patches/handler-triggers.patch` was regenerated for the new handler.
   - **`src/thp_handler.c/.h`:** 256/64 defaults; the interleaving detector, `THP_BURST_EARLY_PERCENT`, `THP_PROMOTION_CPU` and the `early_promotions` counter (both options off by default).
   - **E13c, `src/thp_handler.c/.h`:** EAGAIN requeue with backoff (`THP_COLLAPSE_REQUEUES`, `requeued_collapses`) and the reclaim shrink rule that matches the promotion rule; the sweep gained `--requeues` and the `norequeue` variant; new `thp_study/pipeline_e13c.sh`, `summarize_e13c.py`, `plot_e13.py`, and `run_study.py E13c`.
   - **E14 (finding 18):** `run_study.py E14`, the `newpol` set in `run_external.py` (`E6_SET=newpol`), new `thp_study/pipeline_e14.sh` and `summarize_e14.py`.
   - **Also:** the 256/64 defaults in `config.*.json`, `thp_interpose.c`, `thp_bpf_backend.c` and `thp_bpf.bpf.c`; legacy-threshold pins in `run_study.py` and `run_external.py`.
8. New `thp_study/` folder containing `run_study.py`, `run_fragmented.py` + `fragmenter.c` (E5), `summarize_e5.py`, `analyze.py`, `PROGRESS.md`, this report, `results/` (126 MB of raw manifests), `data/` and `plots/`. The plotting venv is at `/home/advos2026-1/gregory/.venv-thp`; the project's `.venv` has no Python interpreter.
