# Transparent Huge Pages — impact study on the CS477 THP benchmarks

**Run date:** 2026-12-07 · **Host:** Intel Xeon Platinum 8276L (16 vCPU), 31 GiB RAM, no swap, Linux 6.8.0-149-generic
**Samples:** 4,363, all `ok` (E1 2,500 · E2 360 · E3 288 · E4 405 · E5 440 · E7 370), plus **E6:** 438 runs of external benchmarks, all `ok` (3 re-run after an interposer fix, see finding 9). Every sample is a fresh process pinned to CPU 3.
**Passes:** 5 independent passes per configuration (3 for E3), in a shuffled schedule.
**Reproduce:** `python3 thp_study/run_study.py [E1 E2 E3 E4]` and `python3 thp_study/run_fragmented.py` (E5) and `python3 thp_study/run_study.py E7` (reclaim; creates and removes a temporary swap file), and `python3 thp_study/run_external.py` (E6; `E6_SET=interpose` for the handler runs, after `make -C src/interpose`), then `../.venv-thp/bin/python thp_study/analyze.py`, `thp_study/summarize_e5.py` and `thp_study/summarize_e6.py`.
The progress log is in [PROGRESS.md](PROGRESS.md), raw per-sample data in [data/samples.csv](data/samples.csv), and plots in [plots/](plots/).

## TL;DR

| THP setting | Impact on these benchmarks |
|---|---|
| **`enabled`** (`never` → `always`) | **Large.** Steady state is 7–43% faster and population 36–48% faster on dense and random patterns. On sparse patterns it is a **disaster**: RSS grows ~88× (5.8 → 514 MiB) and population is ~60× slower. |
| **`use_zero_page`** | Matters **only for read-before-write code** (`hash`). With `=1` and dense data there are no THPs at all: runtime 1.4–1.7× worse. With sparse data it gives a **25× win**, because a read maps the huge zero page and avoids zeroing 2 MiB. No effect on matrix or chase. |
| **`defrag`** (5 modes) | **Unfragmented (E1): no measurable effect**, everything within ±5%. **Fragmented memory (E5): it decides whether you get huge pages at all.** `always` / `madvise` / `defer+madvise` compact directly and keep ~95% THP coverage, at +70–90% population cost. `defer` and `never` fall back to 4 KiB pages (≤ 1% THP), so the steady state drops to the 4 KiB baseline (chase random +22–26% vs clean memory). `selective` (`MADV_COLLAPSE`) ignores `defrag` and always compacts. |
| **khugepaged** `scan_sleep_millisecs` / `pages_to_scan` | **Controls whether `khugepaged` ever helps.** With defaults (10 s / 4096) nothing is collapsed within 3 s. At 100 ms / 65536 the full 512 MiB is collapsed, and chase gets 18% faster. |
| **khugepaged `max_ptes_none`** | **The bloat valve.** At 511 (default) sparse regions are collapsed: RSS 5.8 → 514 MiB, and sparse chase gets *slower* (50 → 91 ns/op). At ≤ 256 sparse regions are left alone, and dense or phase regions are still collapsed. |
| **khugepaged `defrag`** | No effect (measured on unfragmented memory only). |
| **mTHP sizes** (`hugepages-16kB…1024kB`) | Population cost falls up to ~40% on dense data, but steady-state gains are small (≤ 10%) until 2 MiB. Sparse RSS grows linearly with folio size (16k → 3×, 512k → 88×). Never used by read-first code (`hash`). |
| `shmem_enabled`, `max_ptes_swap`, `max_ptes_shared` | Not exercised: the workloads use private anonymous memory, the host has no swap, and nothing forks. |
| `shrink_underused` | Not present on kernel 6.8 (the driver flag is a no-op). The new **`selective_reclaim`** policy does the equivalent in user space (finding 8). |
| **`selective_reclaim`** (new, E7) | Fixes the "unused huge pages are never reclaimed" problem. **phase:** RSS 515 → 5 MiB (−99%, cold regions paged out), and the hot region keeps its huge page. **partial:** RSS 515 → 259 MiB (−50%, zero subpages freed). Costs +1–16% steady time on those patterns. With the default 1 s cold threshold, dense and random patterns are unchanged (±3%). |
| **External benchmarks** (E6: GUPS, GAPBS, Redis, fleetbench, GraphSAGE) | `always` helps all five: GUPS +44%, PageRank −35%, GraphSAGE −31%, fleetbench −10%, Redis fork 6× faster, but Redis LPUSH p99 latency nearly doubles. `madvise` gives nothing unless the app opts in. **On fragmented memory, opt-in (`MADV_HUGEPAGE`) matters more than `enabled=always`**: GUPS 1.30× vs 1.01×. The project's handler, applied through an LD_PRELOAD interposer, gives the best GUPS (1.62×) but is 1.6–36× slower on programs that keep allocating large blocks (finding 9). |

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
- **Random pattern:** it is slower than *both* baselines (chase 287 ms vs 211 disabled and 119 always; hash 194 vs 112 and 75). Some random-pattern collapses fail: 2,166 failures over 65 samples.
- **Bottom line:** `selective` is a good fit for long-running processes with dense regions and mixed sparsity. For short runs its population cost dominates.

### 3. `use_zero_page`: only matters for read-first access
![zp](plots/E1_zero_page_effect.png)

`hash.c::_prepare` **reads** a slot before writing it, so the first fault on each region is a *read* fault:
- **`use_zero_page=1`:** that read maps the huge zero page. The following write splits it (E1 hash recorded 25,646 `thp_split_pmd` events) and falls back to 4 KiB pages, so `always` gives **no THP**. Dense, random and phase runs are 1.4–1.7× slower. Sparse runs are **25× faster**, because no 2 MiB zeroing happens.
- **`use_zero_page=0`:** the read fault allocates a real THP.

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

There is no THP effect: within 1% under every policy, `defrag` and `use_zero_page` setting. `AnonHugePages` stayed at 0 even with `enabled=always`, because glibc serves these ≤ 8 KiB requests from heap and arena memory that is never 2 MiB-aligned and populated. A TCMalloc comparison was not run, because no `libtcmalloc.so` was supplied.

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

## Limitations / caveats

- **Fragmentation is synthetic:** E1–E4 ran on an unfragmented host, so `khugepaged/defrag` was never stressed. E5 covers the THP `defrag` knob with a synthetic, worst-case pattern (every other 4 KiB page held, all of it movable, proactive compaction off). Real fragmentation also involves unmovable kernel allocations, which compaction cannot undo, so real hosts can be worse for the compaction modes.
- **dTLB counters are partial:** they count user-space reads on the main thread only (`perf_scope` in the C code). `perf_event_paranoid` was 2 during the run and restored to 4 afterwards.
- **Short sparse and phase runs are noisy:** their total runtime is 3–20 ms, so a single ~10 ms stall dominates. The ratios therefore use runtime-weighted sums or medians.
- **E6 has 3 repetitions per configuration** and one machine. Differences under ~5% (most mTHP results, `use_zero_page`) are within noise. The interposer measures the handler on programs it was not written for: it shows the cost of per-allocation containers, not the best possible integration.
- **Single-core pinned runs:** multi-threaded contention on `mmap_lock` and on khugepaged was not studied.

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
5. New `thp_study/` folder containing `run_study.py`, `run_fragmented.py` + `fragmenter.c` (E5), `summarize_e5.py`, `analyze.py`, `PROGRESS.md`, this report, `results/` (126 MB of raw manifests), `data/` and `plots/`. The plotting venv is at `/home/advos2026-1/gregory/.venv-thp`; the project's `.venv` has no Python interpreter.
