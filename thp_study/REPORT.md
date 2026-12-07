# Transparent Huge Pages — impact study on the CS477 THP benchmarks

**Run date:** 2026-12-07 · **Host:** Intel Xeon Platinum 8276L (16 vCPU), 31 GiB RAM, no swap, Linux 6.8.0-149-generic
**Samples:** 3,553, all `ok` (E1 2,500 · E2 360 · E3 288 · E4 405). Every sample is a fresh process pinned to CPU 3.
**Passes:** 5 independent passes per configuration (3 for E3), in a shuffled schedule.
**Reproduce:** `python3 thp_study/run_study.py [E1 E2 E3 E4]`, then `../.venv-thp/bin/python thp_study/analyze.py`.
The progress log is in [PROGRESS.md](PROGRESS.md), raw per-sample data in [data/samples.csv](data/samples.csv), and plots in [plots/](plots/).

## TL;DR

| THP setting | Impact on these benchmarks |
|---|---|
| **`enabled`** (`never` → `always`) | **Large.** Steady state is 7–43% faster and population 36–48% faster on dense and random patterns. On sparse patterns it is a **disaster**: RSS grows ~88× (5.8 → 514 MiB) and population is ~60× slower. |
| **`use_zero_page`** | Matters **only for read-before-write code** (`hash`). With `=1` and dense data there are no THPs at all: runtime 1.4–1.7× worse. With sparse data it gives a **25× win**, because a read maps the huge zero page and avoids zeroing 2 MiB. No effect on matrix or chase. |
| **`defrag`** (5 modes) | **No measurable effect:** everything is within ±5%, inside pass-to-pass noise. Memory was never fragmented (26 GiB free), so compaction was never needed. |
| **khugepaged** `scan_sleep_millisecs` / `pages_to_scan` | **Controls whether `khugepaged` ever helps.** With defaults (10 s / 4096) nothing is collapsed within 3 s. At 100 ms / 65536 the full 512 MiB is collapsed, and chase gets 18% faster. |
| **khugepaged `max_ptes_none`** | **The bloat valve.** At 511 (default) sparse regions are collapsed: RSS 5.8 → 514 MiB, and sparse chase gets *slower* (50 → 91 ns/op). At ≤ 256 sparse regions are left alone, and dense or phase regions are still collapsed. |
| **khugepaged `defrag`** | No effect (no fragmentation). |
| **mTHP sizes** (`hugepages-16kB…1024kB`) | Population cost falls up to ~40% on dense data, but steady-state gains are small (≤ 10%) until 2 MiB. Sparse RSS grows linearly with folio size (16k → 3×, 512k → 88×). Never used by read-first code (`hash`). |
| `shmem_enabled`, `max_ptes_swap`, `max_ptes_shared` | Not exercised: the workloads use private anonymous memory, the host has no swap, and nothing forks. |
| `shrink_underused` | Not present on kernel 6.8 (the driver flag is a no-op). |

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

**Working-set scaling (E2).** The THP gain on chase · dense is largest when the THP-mapped set fits the second-level TLB: −43% at 32 MiB. It shrinks as DRAM latency takes over (−19% at 2 GiB), but never disappears. At 2 GiB the kernel recorded 723 `thp_fault_fallback` events.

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

All 5 modes are within ±5% of `defrag=always` for every policy. Pass-to-pass noise is 3–6% (median coefficient of variation), as the next plot shows. With 26 GiB free, huge-page allocations succeeded without compaction, so `defrag` (when and whether to stall on compaction) never came into play. Measuring it would need a fragmented host (see Limitations).

![noise](plots/E1_pass_variability.png)

The high-variance outliers in that plot are almost all sparse and phase runs, whose total runtime is only 3–20 ms.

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

## Limitations / caveats

- **Unfragmented host:** with 26 GiB free, `defrag` and `khugepaged/defrag` were never stressed. A fragmentation pre-step (filling the page cache, or pinning scattered 4 KiB pages) would be needed to measure them.
- **dTLB counters are partial:** they count user-space reads on the main thread only (`perf_scope` in the C code). `perf_event_paranoid` was 2 during the run and restored to 4 afterwards.
- **Short sparse and phase runs are noisy:** their total runtime is 3–20 ms, so a single ~10 ms stall dominates. The ratios therefore use runtime-weighted sums or medians.
- **Single-core pinned runs:** multi-threaded contention on `mmap_lock` and on khugepaged was not studied.

## Changes made to the project

1. `scripts/evaluation/driver.py`: `sudo -v` asks for a password on this host despite `NOPASSWD` (`verifypw`), so the driver now tries `sudo -n true` first.
2. `scripts/evaluation/environment.py`: **bug fix.** The supervisor wrote `defrag` and `use_zero_page` but never journaled or restored them, and a run left `use_zero_page=1` behind. Both are now journaled and restored.
3. New `thp_study/` folder containing `run_study.py`, `analyze.py`, `PROGRESS.md`, this report, `results/` (126 MB of raw manifests), `data/` and `plots/`. The plotting venv is at `/home/advos2026-1/gregory/.venv-thp`; the project's `.venv` has no Python interpreter.
