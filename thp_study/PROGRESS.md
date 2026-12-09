# THP study — progress log

## Host
- Kernel 6.8.0-149-generic, 16 CPUs, 31 GiB RAM, no swap. PMD THP size 2 MiB.
- Original THP settings: `enabled=madvise`, `defrag=always`, `use_zero_page=0`, `shmem_enabled=never`,
  mTHP sizes 16k–1024k `never`, 2048k `inherit`; khugepaged `scan_sleep=10000ms`, `pages_to_scan=4096`,
  `max_ptes_none=511`, `max_ptes_swap=64`, `max_ptes_shared=256`, `defrag=1`, `alloc_sleep=60000ms`.
- `perf_event_paranoid=4` (blocks dTLB counters) → temporarily set to 2 during the study, then restored.

## THP knobs inventory (`/sys/kernel/mm/transparent_hugepage`)
| Knob | Values | Covered by |
|---|---|---|
| `enabled` | always / madvise / never | E1 (via driver policies), E4 |
| `defrag` | always / defer / defer+madvise / madvise / never | E1 |
| `use_zero_page` | 0 / 1 | E1 |
| `hugepages-{16..2048}kB/enabled` (mTHP) | always / inherit / madvise / never | E4 |
| `khugepaged/scan_sleep_millisecs`, `pages_to_scan` | integers | E3 |
| `khugepaged/max_ptes_none` | 0..511 | E3 |
| `khugepaged/defrag` | 0 / 1 | E3 |
| `khugepaged/max_ptes_swap`, `max_ptes_shared` | integers | not exercised: no swap, no shared/forked pages in the workloads |
| `shmem_enabled` | … | not applicable: the workloads use private anonymous memory |
| `hpage_pmd_size` | read-only | — |
| `shrink_underused` | absent on 6.8 | driver flag is a no-op |

## Benchmark mapping of driver "policies"
- `disabled`: host `enabled=never` + `MADV_NOHUGEPAGE`
- `always`: host `enabled=always` + `MADV_HUGEPAGE` (huge pages at fault time)
- `khugepaged`: host `enabled=madvise`; populate with 4 KiB pages, then `MADV_HUGEPAGE` → background collapse
- `selective`: project's userfaultfd fault-guided promotion (explicit `MADV_COLLAPSE` of dense regions)

## Plan
- Common: 512 MiB working set (256 × 2 MiB regions), 10 steady iterations, pinned to CPU 3,
  **5 passes** (fresh process each, shuffled schedule) per configuration (3 for E3).
- E1: 4 policies × 4 patterns × 5 defrag × 2 use_zero_page × {matrix, chase, hash} + allocation (glibc).
- E2: regions ∈ {16, 64, 256, 1024} (32 MiB → 2 GiB), policies disabled/always/selective.
- E3: khugepaged tunables with a 3 s wait window, patterns dense/sparse/phase.
- E4: one mTHP size at a time (4k baseline, 16k…2048k), `MADV_HUGEPAGE`.

## Project fixes made before running
1. `scripts/evaluation/driver.py`: `sudo -v` fails on this host (NOPASSWD + `verifypw`), so the driver now probes `sudo -n true` first.
2. `scripts/evaluation/environment.py`: the supervisor wrote `defrag` and `use_zero_page` but never journaled or restored them
   (a probe run left `use_zero_page=1`); both are now journaled. `use_zero_page` was manually reset to 0.

## Log
- `2026-12-07 09:25:04` Study run started: experiments ['E4', 'E3', 'E2', 'E1']; originals journaled to `host_original.json`
- `2026-12-07 09:25:04` E4_mthp/size_4kB: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000, transparent_hugepage/enabled=madvise, transparent_hugepage/defrag=always, transparent_hugepage/use_zero_page=0, transparent_hugepage/hugepages-16kB/enabled=never, transparent_hugepage/hugepages-32kB/enabled=never, transparent_hugepage/hugepages-64kB/enabled=never, transparent_hugepage/hugepages-128kB/enabled=never, transparent_hugepage/hugepages-256kB/enabled=never, transparent_hugepage/hugepages-512kB/enabled=never, transparent_hugepage/hugepages-1024kB/enabled=never, transparent_hugepage/hugepages-2048kB/enabled=never)
- `2026-12-07 09:25:30` E4_mthp/size_4kB: END rc=0 in 25.9s, samples {'ok': 45}, vmstat {}
- `2026-12-07 09:25:30` E4_mthp/size_16kB: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000, transparent_hugepage/enabled=madvise, transparent_hugepage/defrag=always, transparent_hugepage/use_zero_page=0, transparent_hugepage/hugepages-16kB/enabled=madvise, transparent_hugepage/hugepages-32kB/enabled=never, transparent_hugepage/hugepages-64kB/enabled=never, transparent_hugepage/hugepages-128kB/enabled=never, transparent_hugepage/hugepages-256kB/enabled=never, transparent_hugepage/hugepages-512kB/enabled=never, transparent_hugepage/hugepages-1024kB/enabled=never, transparent_hugepage/hugepages-2048kB/enabled=never)
- `2026-12-07 09:25:54` E4_mthp/size_16kB: END rc=0 in 24.4s, samples {'ok': 45}, vmstat {}
- `2026-12-07 09:25:54` E4_mthp/size_32kB: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000, transparent_hugepage/enabled=madvise, transparent_hugepage/defrag=always, transparent_hugepage/use_zero_page=0, transparent_hugepage/hugepages-16kB/enabled=never, transparent_hugepage/hugepages-32kB/enabled=madvise, transparent_hugepage/hugepages-64kB/enabled=never, transparent_hugepage/hugepages-128kB/enabled=never, transparent_hugepage/hugepages-256kB/enabled=never, transparent_hugepage/hugepages-512kB/enabled=never, transparent_hugepage/hugepages-1024kB/enabled=never, transparent_hugepage/hugepages-2048kB/enabled=never)
- `2026-12-07 09:26:18` E4_mthp/size_32kB: END rc=0 in 24.0s, samples {'ok': 45}, vmstat {}
- `2026-12-07 09:26:18` E4_mthp/size_64kB: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000, transparent_hugepage/enabled=madvise, transparent_hugepage/defrag=always, transparent_hugepage/use_zero_page=0, transparent_hugepage/hugepages-16kB/enabled=never, transparent_hugepage/hugepages-32kB/enabled=never, transparent_hugepage/hugepages-64kB/enabled=madvise, transparent_hugepage/hugepages-128kB/enabled=never, transparent_hugepage/hugepages-256kB/enabled=never, transparent_hugepage/hugepages-512kB/enabled=never, transparent_hugepage/hugepages-1024kB/enabled=never, transparent_hugepage/hugepages-2048kB/enabled=never)
- `2026-12-07 09:26:42` E4_mthp/size_64kB: END rc=0 in 24.2s, samples {'ok': 45}, vmstat {}
- `2026-12-07 09:26:42` E4_mthp/size_128kB: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000, transparent_hugepage/enabled=madvise, transparent_hugepage/defrag=always, transparent_hugepage/use_zero_page=0, transparent_hugepage/hugepages-16kB/enabled=never, transparent_hugepage/hugepages-32kB/enabled=never, transparent_hugepage/hugepages-64kB/enabled=never, transparent_hugepage/hugepages-128kB/enabled=madvise, transparent_hugepage/hugepages-256kB/enabled=never, transparent_hugepage/hugepages-512kB/enabled=never, transparent_hugepage/hugepages-1024kB/enabled=never, transparent_hugepage/hugepages-2048kB/enabled=never)
- `2026-12-07 09:27` **Note (analysis):** dTLB counters confirmed working (paranoid=2). The `hash` workload gets **no** fault-time THP/mTHP
  even with `MADV_HUGEPAGE`: `hash.c::_prepare` *reads* a slot before writing it, so the first fault on each region is a read fault →
  zero page (4 KiB, or the huge zero page with `use_zero_page=1`, which is split on the later write COW). Read-before-write defeats
  fault-time THP; only khugepaged / explicit collapse can promote it. Expect `hash` to be insensitive to `enabled`/mTHP in E1/E4.
- `2026-12-07 09:27:06` E4_mthp/size_128kB: END rc=0 in 23.9s, samples {'ok': 45}, vmstat {}
- `2026-12-07 09:27:06` E4_mthp/size_256kB: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000, transparent_hugepage/enabled=madvise, transparent_hugepage/defrag=always, transparent_hugepage/use_zero_page=0, transparent_hugepage/hugepages-16kB/enabled=never, transparent_hugepage/hugepages-32kB/enabled=never, transparent_hugepage/hugepages-64kB/enabled=never, transparent_hugepage/hugepages-128kB/enabled=never, transparent_hugepage/hugepages-256kB/enabled=madvise, transparent_hugepage/hugepages-512kB/enabled=never, transparent_hugepage/hugepages-1024kB/enabled=never, transparent_hugepage/hugepages-2048kB/enabled=never)
- `2026-12-07 09:27:31` E4_mthp/size_256kB: END rc=0 in 24.4s, samples {'ok': 45}, vmstat {}
- `2026-12-07 09:27:31` E4_mthp/size_512kB: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000, transparent_hugepage/enabled=madvise, transparent_hugepage/defrag=always, transparent_hugepage/use_zero_page=0, transparent_hugepage/hugepages-16kB/enabled=never, transparent_hugepage/hugepages-32kB/enabled=never, transparent_hugepage/hugepages-64kB/enabled=never, transparent_hugepage/hugepages-128kB/enabled=never, transparent_hugepage/hugepages-256kB/enabled=never, transparent_hugepage/hugepages-512kB/enabled=madvise, transparent_hugepage/hugepages-1024kB/enabled=never, transparent_hugepage/hugepages-2048kB/enabled=never)
- `2026-12-07 09:27:56` E4_mthp/size_512kB: END rc=0 in 25.3s, samples {'ok': 45}, vmstat {}
- `2026-12-07 09:27:56` E4_mthp/size_1024kB: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000, transparent_hugepage/enabled=madvise, transparent_hugepage/defrag=always, transparent_hugepage/use_zero_page=0, transparent_hugepage/hugepages-16kB/enabled=never, transparent_hugepage/hugepages-32kB/enabled=never, transparent_hugepage/hugepages-64kB/enabled=never, transparent_hugepage/hugepages-128kB/enabled=never, transparent_hugepage/hugepages-256kB/enabled=never, transparent_hugepage/hugepages-512kB/enabled=never, transparent_hugepage/hugepages-1024kB/enabled=madvise, transparent_hugepage/hugepages-2048kB/enabled=never)
- `2026-12-07 09:28:21` E4_mthp/size_1024kB: END rc=0 in 25.4s, samples {'ok': 45}, vmstat {}
- `2026-12-07 09:28:21` E4_mthp/size_2048kB: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000, transparent_hugepage/enabled=madvise, transparent_hugepage/defrag=always, transparent_hugepage/use_zero_page=0, transparent_hugepage/hugepages-16kB/enabled=never, transparent_hugepage/hugepages-32kB/enabled=never, transparent_hugepage/hugepages-64kB/enabled=never, transparent_hugepage/hugepages-128kB/enabled=never, transparent_hugepage/hugepages-256kB/enabled=never, transparent_hugepage/hugepages-512kB/enabled=never, transparent_hugepage/hugepages-1024kB/enabled=never, transparent_hugepage/hugepages-2048kB/enabled=madvise)
- `2026-12-07 09:28:43` E4_mthp/size_2048kB: END rc=0 in 22.0s, samples {'ok': 45}, vmstat {thp_fault_alloc: 11520}
- `2026-12-07 09:28:43` E3_khugepaged/default_sleep10000_scan4096: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-07 09:30:47` E3_khugepaged/default_sleep10000_scan4096: END rc=0 in 123.7s, samples {'ok': 36}, vmstat {thp_collapse_alloc: 8}
- `2026-12-07 09:30:47` E3_khugepaged/sleep1000_scan4096: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=1000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-07 09:32:50` E3_khugepaged/sleep1000_scan4096: END rc=0 in 123.2s, samples {'ok': 36}, vmstat {thp_collapse_alloc: 419}
- `2026-12-07 09:32:50` E3_khugepaged/sleep100_scan4096: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=100, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-07 09:34:54` E3_khugepaged/sleep100_scan4096: END rc=0 in 123.3s, samples {'ok': 36}, vmstat {thp_collapse_alloc: 3990}
- `2026-12-07 09:34:54` E3_khugepaged/sleep100_scan65536: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=100, transparent_hugepage/khugepaged/pages_to_scan=65536, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-07 09:36:57` E3_khugepaged/sleep100_scan65536: END rc=0 in 123.0s, samples {'ok': 36}, vmstat {thp_collapse_alloc: 4608}
- `2026-12-07 09:36:57` E3_khugepaged/fast_maxptesnone256: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=100, transparent_hugepage/khugepaged/pages_to_scan=65536, transparent_hugepage/khugepaged/max_ptes_none=256, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-07 09:39:00` E3_khugepaged/fast_maxptesnone256: END rc=0 in 123.0s, samples {'ok': 36}, vmstat {thp_collapse_alloc: 3072}
- `2026-12-07 09:39:00` E3_khugepaged/fast_maxptesnone64: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=100, transparent_hugepage/khugepaged/pages_to_scan=65536, transparent_hugepage/khugepaged/max_ptes_none=64, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-07 09:41:02` E3_khugepaged/fast_maxptesnone64: END rc=0 in 122.8s, samples {'ok': 36}, vmstat {thp_collapse_alloc: 3072}
- `2026-12-07 09:41:02` E3_khugepaged/fast_maxptesnone0: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=100, transparent_hugepage/khugepaged/pages_to_scan=65536, transparent_hugepage/khugepaged/max_ptes_none=0, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-07 09:43:05` E3_khugepaged/fast_maxptesnone0: END rc=0 in 123.0s, samples {'ok': 36}, vmstat {thp_collapse_alloc: 3072}
- `2026-12-07 09:43:05` E3_khugepaged/fast_khdefrag0: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=100, transparent_hugepage/khugepaged/pages_to_scan=65536, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=0, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-07 09:45:09` E3_khugepaged/fast_khdefrag0: END rc=0 in 123.3s, samples {'ok': 36}, vmstat {thp_collapse_alloc: 4608}
- `2026-12-07 09:45:09` E2_scaling/regions_16: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-07 09:45:18` E2_scaling/regions_16: END rc=0 in 9.4s, samples {'ok': 90}, vmstat {thp_fault_alloc: 508, thp_collapse_alloc: 491, thp_split_pmd: 6}
- `2026-12-07 09:45:18` E2_scaling/regions_64: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-07 09:45:51` E2_scaling/regions_64: END rc=0 in 32.4s, samples {'ok': 90}, vmstat {thp_fault_alloc: 1963, thp_collapse_alloc: 1925, thp_split_pmd: 14}
- `2026-12-07 09:45:51` E2_scaling/regions_256: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-07 09:47:56` E2_scaling/regions_256: END rc=0 in 125.0s, samples {'ok': 90}, vmstat {thp_fault_alloc: 7906, thp_collapse_alloc: 7664, thp_split_pmd: 9}
- `2026-12-07 09:47:56` E2_scaling/regions_1024: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-07 09:55:30` E2_scaling/regions_1024: END rc=0 in 454.5s, samples {'ok': 90}, vmstat {thp_fault_alloc: 34351, thp_fault_fallback: 723, thp_collapse_alloc: 28579, thp_split_pmd: 111}
- `2026-12-07 09:55:30` E1_sweep/matrix: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-07 09:56` **Correction to the hash note above:** E2/E4 show `hash` *does* get 2 MiB THP when `use_zero_page=0`
  (on 6.8 a read fault in a THP-eligible VMA allocates a real THP unless the huge zero page is enabled). Read-before-write
  defeats THP only with `use_zero_page=1` (huge zero page → split on write) and for **mTHP < 2 MiB** (read faults always
  map the 4 KiB zero page; mTHP folios are allocated only on write faults) — hence hash is flat across 16k–1024k in E4.
- `2026-12-07 09:56` Interim E2–E4 analysis done (`thp_study/analyze.py`); plots in `thp_study/plots/`. E1 sweep in progress.
- `2026-12-07 10:12:42` E1_sweep/matrix: END rc=0 in 1031.5s, samples {'ok': 800}, vmstat {thp_fault_alloc: 77381, thp_fault_fallback: 523, thp_collapse_alloc: 41847, thp_split_pmd: 98}
- `2026-12-07 10:12:42` E1_sweep/chase: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-07 10:23:56` E1_sweep/chase: END rc=0 in 674.7s, samples {'ok': 800}, vmstat {thp_fault_alloc: 52846, thp_collapse_alloc: 38452, thp_split_pmd: 21}
- `2026-12-07 10:23:56` E1_sweep/hash: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-07 10:37:31` E1_sweep/hash: END rc=0 in 815.1s, samples {'ok': 800}, vmstat {thp_fault_alloc: 27285, thp_collapse_alloc: 38550, thp_split_pmd: 25646}
- `2026-12-07 10:37:31` E1_sweep/allocation: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-07 10:38:09` E1_sweep/allocation: END rc=0 in 37.7s, samples {'ok': 100}, vmstat {thp_fault_alloc: 13, thp_collapse_alloc: 16, thp_split_pmd: 17}
- `2026-12-07 10:38:09` Host THP / khugepaged / perf settings restored to original values.
- `2026-12-07 10:38:09` Study run finished.
- `2026-12-07 10:55` **All experiments complete: 3,553 / 3,553 samples ok.** Host settings verified restored (enabled=madvise, defrag=always,
  use_zero_page=0, khugepaged defaults, mTHP never, perf_event_paranoid=4; supervisor journal cleared).
- `2026-12-07 10:55` Analysis finished: 13 plots in `plots/`, aggregate CSVs in `data/`. Heatmaps use runtime-weighted ratios
  (a geomean was distorted by ~10 ms stalls on 3 ms sparse runs). Findings written to [REPORT.md](REPORT.md).

## Status: DONE
- `2026-12-07 10:46:06` Study run started: experiments ['E2']; originals journaled to `host_original.json`
- `2026-12-07 10:46:06` E2_scaling/regions_16: already done, skipped
- `2026-12-07 10:46:06` E2_scaling/regions_64: already done, skipped
- `2026-12-07 10:46:06` E2_scaling/regions_256: already done, skipped
- `2026-12-07 10:46:06` E2_scaling/regions_1024: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-07 10:53:33` E2_scaling/regions_1024: END rc=0 in 447.3s, samples {'ok': 90}, vmstat {thp_fault_alloc: 30878, thp_collapse_alloc: 30754, thp_split_pmd: 19}
- `2026-12-07 10:53:33` Host THP / khugepaged / perf settings restored to original values.
- `2026-12-07 10:53:33` Study run finished.
- `2026-12-07 11:00:23` E5_fragmentation: START, 440 single-sample runs (5 reps x clean/fragmented), regions=1024, fragmenter reserve 256 MiB, compaction_proactiveness=0
- `2026-12-07 11:11:54` E5_fragmentation: 44/440 done, 0 failures, 12 min elapsed
- `2026-12-07 11:27:21` E5_fragmentation: 88/440 done, 0 failures, 27 min elapsed
- `2026-12-07 11:42:47` E5_fragmentation: 132/440 done, 0 failures, 42 min elapsed
- `2026-12-07 11:54:49` E5_fragmentation: 176/440 done, 0 failures, 54 min elapsed
- `2026-12-07 12:08:38` E5_fragmentation: 220/440 done, 0 failures, 68 min elapsed
- `2026-12-07 12:22:24` E5_fragmentation: 264/440 done, 0 failures, 82 min elapsed
- `2026-12-07 12:36:51` E5_fragmentation: 308/440 done, 0 failures, 96 min elapsed
- `2026-12-07 12:49:36` E5_fragmentation: 352/440 done, 0 failures, 109 min elapsed
- `2026-12-07 13:03:56` E5_fragmentation: 396/440 done, 0 failures, 124 min elapsed
- `2026-12-07 13:17:09` E5_fragmentation: 440/440 done, 0 failures, 137 min elapsed
- `2026-12-07 13:17:09` Host THP / khugepaged / perf settings restored to original values.
- `2026-12-07 13:17:09` E5_fragmentation: END, 440 runs, 0 failures, 137 min
- `2026-12-07 13:44` **E5 done** (440/440 ok). Findings added to REPORT.md (finding 4b, TL;DR, limitations); E2 2 GiB sentence corrected with the re-run (−15%, no fallbacks). Plot: plots/E5_defrag_fragmented.png.
- `2026-12-07 14:38:46` Study run started: experiments ['E5']; originals journaled to `host_original.json`
- `2026-12-07 14:38:46` Temporary swap enabled: `/var/tmp/thp-study.swap` (4 GiB)
- `2026-12-07 14:38:46` E5_reclaim/main: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-07 14:54:04` E5_reclaim/main: END rc=0 in 918.2s, samples {'ok': 300}, vmstat {thp_fault_alloc: 38550, thp_collapse_alloc: 33830, thp_split_pmd: 10091}
- `2026-12-07 14:54:04` E5_reclaim/idle_gap: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-07 14:57:31` E5_reclaim/idle_gap: END rc=0 in 206.2s, samples {'ok': 40}, vmstat {thp_fault_alloc: 80, thp_collapse_alloc: 15444, thp_split_pmd: 5303}
- `2026-12-07 14:57:31` E5_reclaim/cold_epochs_1: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-07 14:58:08` E5_reclaim/cold_epochs_1: END rc=0 in 37.8s, samples {'ok': 10}, vmstat {thp_collapse_alloc: 3679, thp_split_pmd: 2362}
- `2026-12-07 14:58:08` E5_reclaim/cold_epochs_3: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-07 14:58:47` E5_reclaim/cold_epochs_3: END rc=0 in 38.2s, samples {'ok': 10}, vmstat {thp_fault_alloc: 40, thp_collapse_alloc: 4189, thp_split_pmd: 2132}
- `2026-12-07 14:58:47` E5_reclaim/cold_epochs_10: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-07 14:59:22` E5_reclaim/cold_epochs_10: END rc=0 in 34.8s, samples {'ok': 10}, vmstat {thp_collapse_alloc: 2604, thp_split_pmd: 1323}
- `2026-12-07 14:59:26` E5_reclaim/timeline/chase_phase_wait0_selective: rc=0, 215 points
- `2026-12-07 14:59:30` E5_reclaim/timeline/chase_partial_wait0_selective: rc=0, 210 points
- `2026-12-07 14:59:36` E5_reclaim/timeline/chase_dense_wait1500_selective: rc=0, 288 points
- `2026-12-07 14:59:41` E5_reclaim/timeline/chase_phase_wait0_selective_reclaim: rc=0, 212 points
- `2026-12-07 14:59:45` E5_reclaim/timeline/chase_partial_wait0_selective_reclaim: rc=0, 199 points
- `2026-12-07 14:59:51` E5_reclaim/timeline/chase_dense_wait1500_selective_reclaim: rc=0, 285 points
- `2026-12-07 14:59:51` Temporary swap removed: `/var/tmp/thp-study.swap`
- `2026-12-07 14:59:51` Host THP / khugepaged / perf settings restored to original values.
- `2026-12-07 14:59:51` Study run finished.

## Follow-up: reclaiming unused huge pages (`selective_reclaim`, E7)
- `2026-12-07 15:05` Request: the handler should also split and reclaim unused huge pages (the phase note). Analysis: phase RSS is
  514.8 MiB under `disabled` too, so phase memory is **cold live data** (needs pageout to swap), not huge-page waste. The real
  huge-page waste is **zero-filled subpages**. Agreed design with the user: zero-subpage shrink + cold-region demotion, with temporary swap.
- Implemented the `selective_reclaim` policy (reclaim thread, PROT_NONE/SIGSEGV access sampling, `MADV_DONTNEED` of zero subpages
  under a PROT_READ guard, `MADV_PAGEOUT` demotion, `MADV_COLLAPSE` re-promotion). New `partial` pattern, `--min-steady-ms`.
- Bugs found and fixed while testing:
  1. Demoted regions were never re-promoted, which caused hot-region splits on a swapless host.
  2. `MADV_COLLAPSE` failed with EAGAIN because of concurrent `mprotect` VMA splits; fixed by gating reclaim rounds against pending collapses.
  3. Sampled-state tracking read the guard instead of a reclaimer-owned flag, so hot regions were never counted as hot.
- Correctness: 45+ runs of the 8-thread `correctness` workload with aggressive reclaim (2 ms rounds) → **0 failures**.
- zram not available (module not built for 6.8.0-149) → temporary 4 GiB swap file `/var/tmp/thp-study.swap`.
- `2026-12-07 14:38–14:59` E7 ran (originally logged as `E5_reclaim`): 370 / 370 samples ok. Swap file removed; config.local.json,
  THP/khugepaged/perf settings restored (verified).
- `2026-12-07 15:10` **Renamed `E5_reclaim` → `E7_reclaim`.** E5 (defrag × fragmentation) and E6 (external benchmarks) belong to another
  session. My analysis briefly overwrote that session's `data/E5_summary.csv`; it was regenerated with `summarize_e5.py`
  (`E5_SUMMARY.md` byte-identical).
- Sensitivity showed `reclaim_cold_epochs=3` causes false demotions during selective's ~1–2 s population → default raised to **10** (1 s).
- Findings written to REPORT.md, finding 8. Plots: `plots/E7_*.png`.

## Status: DONE (E1–E4, E7 by this session; E5, E6 by other sessions)
- `2026-12-07 15:07:12` E6_external: START, 378 runs (26 configs, 5 cases, 3 reps); compaction_proactiveness=0
- `2026-12-07 15:50:07` E6_external: 25/378 done, 0 failures, 0.7 h elapsed, ETA 10.0 h
- `2026-12-07 16:00:33` Host THP / khugepaged / perf settings restored to original values.
- `2026-12-07 16:37:34` E6_external: START, 378 runs (26 configs, 5 cases, 3 reps); compaction_proactiveness=0
- `2026-12-07 16:37:34` E6_external: 25/378 done, 0 failures, 0.0 h elapsed, ETA 0.0 h
- `2026-12-07 17:11:44` E6_external: 50/378 done, 0 failures, 0.6 h elapsed, ETA 9.3 h
- `2026-12-07 17:56:15` E6_external: 75/378 done, 0 failures, 1.3 h elapsed, ETA 8.8 h
- `2026-12-07 18:40:36` E6_external: 100/378 done, 0 failures, 2.1 h elapsed, ETA 8.1 h
- `2026-12-07 19:27:23` E6_external: 125/378 done, 0 failures, 2.8 h elapsed, ETA 7.5 h
- `2026-12-07 20:06:16` E6_external: 150/378 done, 0 failures, 3.5 h elapsed, ETA 6.6 h
- `2026-12-07 20:47:12` E6_external: 175/378 done, 0 failures, 4.2 h elapsed, ETA 5.8 h
- `2026-12-07 21:27:22` E6_external: 200/378 done, 0 failures, 4.8 h elapsed, ETA 5.1 h
- `2026-12-07 22:12:49` E6_external: 225/378 done, 0 failures, 5.6 h elapsed, ETA 4.4 h
- `2026-12-07 23:01:34` E6_external: 250/378 done, 0 failures, 6.4 h elapsed, ETA 3.7 h
- `2026-12-07 23:45:12` E6_external: 275/378 done, 0 failures, 7.1 h elapsed, ETA 3.0 h
- `2026-12-08 00:27:18` E6_external: 300/378 done, 0 failures, 7.8 h elapsed, ETA 2.3 h
- `2026-12-08 01:08:41` E6_external: 325/378 done, 0 failures, 8.5 h elapsed, ETA 1.5 h
- `2026-12-08 01:55:21` E6_external: 350/378 done, 0 failures, 9.3 h elapsed, ETA 0.8 h
- `2026-12-08 02:40:10` E6_external: 375/378 done, 0 failures, 10.0 h elapsed, ETA 0.1 h
- `2026-12-08 02:46:30` Host THP / khugepaged / perf settings restored to original values.
- `2026-12-08 02:46:30` E6_external: END, 378 runs, 0 failures, 10.1 h
- `2026-12-08 02:47:40` E6_external: START, 378 runs (26 configs, 5 cases, 3 reps); compaction_proactiveness=0
- `2026-12-08 03:14:20` E6_external: 25/378 done, 0 failures, 0.4 h elapsed, ETA 9.8 h
- `2026-12-08 03:14:20` E6_external: 50/378 done, 0 failures, 0.4 h elapsed, ETA 9.1 h
- `2026-12-08 03:14:20` E6_external: 75/378 done, 0 failures, 0.4 h elapsed, ETA 8.4 h
- `2026-12-08 03:14:20` E6_external: 100/378 done, 0 failures, 0.4 h elapsed, ETA 7.7 h
- `2026-12-08 03:14:20` E6_external: 125/378 done, 0 failures, 0.4 h elapsed, ETA 7.0 h
- `2026-12-08 03:14:20` E6_external: 150/378 done, 0 failures, 0.4 h elapsed, ETA 6.3 h
- `2026-12-08 03:14:20` E6_external: 175/378 done, 0 failures, 0.4 h elapsed, ETA 5.6 h
- `2026-12-08 03:14:20` E6_external: 200/378 done, 0 failures, 0.4 h elapsed, ETA 4.9 h
- `2026-12-08 03:14:20` E6_external: 225/378 done, 0 failures, 0.4 h elapsed, ETA 4.3 h
- `2026-12-08 03:14:20` E6_external: 250/378 done, 0 failures, 0.4 h elapsed, ETA 3.6 h
- `2026-12-08 03:14:20` E6_external: 275/378 done, 0 failures, 0.4 h elapsed, ETA 2.9 h
- `2026-12-08 03:14:20` E6_external: 300/378 done, 0 failures, 0.4 h elapsed, ETA 2.2 h
- `2026-12-08 03:14:20` E6_external: 325/378 done, 0 failures, 0.4 h elapsed, ETA 1.5 h
- `2026-12-08 03:14:20` E6_external: 350/378 done, 0 failures, 0.4 h elapsed, ETA 0.8 h
- `2026-12-08 03:14:20` E6_external: 375/378 done, 0 failures, 0.4 h elapsed, ETA 0.1 h
- `2026-12-08 03:14:20` Host THP / khugepaged / perf settings restored to original values.
- `2026-12-08 03:14:20` E6_external: END, 378 runs, 0 failures, 0.4 h
- `2026-12-08 03:14:27` E6_external: START, 60 runs (4 configs, 5 cases, 3 reps); compaction_proactiveness=0
- `2026-12-08 04:34:51` E6_external: 25/60 done, 0 failures, 1.3 h elapsed, ETA 1.9 h
- `2026-12-08 05:36:11` E6_external: frag__interpose_selective_reclaim/gapbs/r1 -> rc=1 1896.2s
- `2026-12-08 06:37:29` E6_external: frag__interpose_selective_reclaim/gapbs/r2 -> rc=1 1896.2s
- `2026-12-08 06:51:25` E6_external: 50/60 done, 2 failures, 3.6 h elapsed, ETA 0.7 h
- `2026-12-08 07:22:39` Host THP / khugepaged / perf settings restored to original values.
- `2026-12-08 07:22:39` E6_external: END, 60 runs, 2 failures, 4.1 h
- `2026-12-08 10:03:12` E6_external: START, 60 runs (4 configs, 5 cases, 3 reps); compaction_proactiveness=0
- `2026-12-08 10:06:14` E6_external: 25/60 done, 0 failures, 0.1 h elapsed, ETA 1.8 h
- `2026-12-08 10:12:24` E6_external: 50/60 done, 0 failures, 0.2 h elapsed, ETA 0.5 h
- `2026-12-08 10:12:24` Host THP / khugepaged / perf settings restored to original values.
- `2026-12-08 10:12:24` E6_external: END, 60 runs, 0 failures, 0.2 h
- `2026-12-08 13:31:42` Study run started: experiments ['E4']; originals journaled to `host_original.json`
- `2026-12-08 13:31:42` E4_mthp_rerun68/size_4kB: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000, transparent_hugepage/enabled=madvise, transparent_hugepage/defrag=always, transparent_hugepage/use_zero_page=0, transparent_hugepage/hugepages-16kB/enabled=never, transparent_hugepage/hugepages-32kB/enabled=never, transparent_hugepage/hugepages-64kB/enabled=never, transparent_hugepage/hugepages-128kB/enabled=never, transparent_hugepage/hugepages-256kB/enabled=never, transparent_hugepage/hugepages-512kB/enabled=never, transparent_hugepage/hugepages-1024kB/enabled=never, transparent_hugepage/hugepages-2048kB/enabled=never)
- `2026-12-08 13:32:09` E4_mthp_rerun68/size_4kB: END rc=0 in 27.1s, samples {'ok': 45}, vmstat {}
- `2026-12-08 13:32:09` E4_mthp_rerun68/size_16kB: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000, transparent_hugepage/enabled=madvise, transparent_hugepage/defrag=always, transparent_hugepage/use_zero_page=0, transparent_hugepage/hugepages-16kB/enabled=madvise, transparent_hugepage/hugepages-32kB/enabled=never, transparent_hugepage/hugepages-64kB/enabled=never, transparent_hugepage/hugepages-128kB/enabled=never, transparent_hugepage/hugepages-256kB/enabled=never, transparent_hugepage/hugepages-512kB/enabled=never, transparent_hugepage/hugepages-1024kB/enabled=never, transparent_hugepage/hugepages-2048kB/enabled=never)
- `2026-12-08 13:32:34` E4_mthp_rerun68/size_16kB: END rc=0 in 25.0s, samples {'ok': 45}, vmstat {}
- `2026-12-08 13:32:34` E4_mthp_rerun68/size_32kB: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000, transparent_hugepage/enabled=madvise, transparent_hugepage/defrag=always, transparent_hugepage/use_zero_page=0, transparent_hugepage/hugepages-16kB/enabled=never, transparent_hugepage/hugepages-32kB/enabled=madvise, transparent_hugepage/hugepages-64kB/enabled=never, transparent_hugepage/hugepages-128kB/enabled=never, transparent_hugepage/hugepages-256kB/enabled=never, transparent_hugepage/hugepages-512kB/enabled=never, transparent_hugepage/hugepages-1024kB/enabled=never, transparent_hugepage/hugepages-2048kB/enabled=never)
- `2026-12-08 13:32:58` E4_mthp_rerun68/size_32kB: END rc=0 in 24.4s, samples {'ok': 45}, vmstat {}
- `2026-12-08 13:32:58` E4_mthp_rerun68/size_64kB: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000, transparent_hugepage/enabled=madvise, transparent_hugepage/defrag=always, transparent_hugepage/use_zero_page=0, transparent_hugepage/hugepages-16kB/enabled=never, transparent_hugepage/hugepages-32kB/enabled=never, transparent_hugepage/hugepages-64kB/enabled=madvise, transparent_hugepage/hugepages-128kB/enabled=never, transparent_hugepage/hugepages-256kB/enabled=never, transparent_hugepage/hugepages-512kB/enabled=never, transparent_hugepage/hugepages-1024kB/enabled=never, transparent_hugepage/hugepages-2048kB/enabled=never)
- `2026-12-08 13:33:22` E4_mthp_rerun68/size_64kB: END rc=0 in 24.0s, samples {'ok': 45}, vmstat {}
- `2026-12-08 13:33:22` E4_mthp_rerun68/size_128kB: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000, transparent_hugepage/enabled=madvise, transparent_hugepage/defrag=always, transparent_hugepage/use_zero_page=0, transparent_hugepage/hugepages-16kB/enabled=never, transparent_hugepage/hugepages-32kB/enabled=never, transparent_hugepage/hugepages-64kB/enabled=never, transparent_hugepage/hugepages-128kB/enabled=madvise, transparent_hugepage/hugepages-256kB/enabled=never, transparent_hugepage/hugepages-512kB/enabled=never, transparent_hugepage/hugepages-1024kB/enabled=never, transparent_hugepage/hugepages-2048kB/enabled=never)
- `2026-12-08 13:33:46` E4_mthp_rerun68/size_128kB: END rc=0 in 23.9s, samples {'ok': 45}, vmstat {}
- `2026-12-08 13:33:46` E4_mthp_rerun68/size_256kB: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000, transparent_hugepage/enabled=madvise, transparent_hugepage/defrag=always, transparent_hugepage/use_zero_page=0, transparent_hugepage/hugepages-16kB/enabled=never, transparent_hugepage/hugepages-32kB/enabled=never, transparent_hugepage/hugepages-64kB/enabled=never, transparent_hugepage/hugepages-128kB/enabled=never, transparent_hugepage/hugepages-256kB/enabled=madvise, transparent_hugepage/hugepages-512kB/enabled=never, transparent_hugepage/hugepages-1024kB/enabled=never, transparent_hugepage/hugepages-2048kB/enabled=never)
- `2026-12-08 13:34:11` E4_mthp_rerun68/size_256kB: END rc=0 in 24.4s, samples {'ok': 45}, vmstat {}
- `2026-12-08 13:34:11` E4_mthp_rerun68/size_512kB: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000, transparent_hugepage/enabled=madvise, transparent_hugepage/defrag=always, transparent_hugepage/use_zero_page=0, transparent_hugepage/hugepages-16kB/enabled=never, transparent_hugepage/hugepages-32kB/enabled=never, transparent_hugepage/hugepages-64kB/enabled=never, transparent_hugepage/hugepages-128kB/enabled=never, transparent_hugepage/hugepages-256kB/enabled=never, transparent_hugepage/hugepages-512kB/enabled=madvise, transparent_hugepage/hugepages-1024kB/enabled=never, transparent_hugepage/hugepages-2048kB/enabled=never)
- `2026-12-08 13:34:36` E4_mthp_rerun68/size_512kB: END rc=0 in 25.4s, samples {'ok': 45}, vmstat {thp_split_pmd: 2}
- `2026-12-08 13:34:36` E4_mthp_rerun68/size_1024kB: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000, transparent_hugepage/enabled=madvise, transparent_hugepage/defrag=always, transparent_hugepage/use_zero_page=0, transparent_hugepage/hugepages-16kB/enabled=never, transparent_hugepage/hugepages-32kB/enabled=never, transparent_hugepage/hugepages-64kB/enabled=never, transparent_hugepage/hugepages-128kB/enabled=never, transparent_hugepage/hugepages-256kB/enabled=never, transparent_hugepage/hugepages-512kB/enabled=never, transparent_hugepage/hugepages-1024kB/enabled=madvise, transparent_hugepage/hugepages-2048kB/enabled=never)
- `2026-12-08 13:35:02` E4_mthp_rerun68/size_1024kB: END rc=0 in 25.8s, samples {'ok': 45}, vmstat {}
- `2026-12-08 13:35:02` E4_mthp_rerun68/size_2048kB: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000, transparent_hugepage/enabled=madvise, transparent_hugepage/defrag=always, transparent_hugepage/use_zero_page=0, transparent_hugepage/hugepages-16kB/enabled=never, transparent_hugepage/hugepages-32kB/enabled=never, transparent_hugepage/hugepages-64kB/enabled=never, transparent_hugepage/hugepages-128kB/enabled=never, transparent_hugepage/hugepages-256kB/enabled=never, transparent_hugepage/hugepages-512kB/enabled=never, transparent_hugepage/hugepages-1024kB/enabled=never, transparent_hugepage/hugepages-2048kB/enabled=madvise)
- `2026-12-08 13:35:24` E4_mthp_rerun68/size_2048kB: END rc=0 in 21.8s, samples {'ok': 45}, vmstat {thp_fault_alloc: 11520}
- `2026-12-08 13:35:24` Host THP / khugepaged / perf settings restored to original values.
- `2026-12-08 13:35:24` Study run finished.
- `2026-12-08 13:45:29` Study run started: experiments ['E4', 'E3', 'E2', 'E1']; originals journaled to `host_original.json`
- `2026-12-08 13:45:29` E4_mthp_k617/size_4kB: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000, transparent_hugepage/enabled=madvise, transparent_hugepage/defrag=always, transparent_hugepage/use_zero_page=0, transparent_hugepage/hugepages-16kB/enabled=never, transparent_hugepage/hugepages-32kB/enabled=never, transparent_hugepage/hugepages-64kB/enabled=never, transparent_hugepage/hugepages-128kB/enabled=never, transparent_hugepage/hugepages-256kB/enabled=never, transparent_hugepage/hugepages-512kB/enabled=never, transparent_hugepage/hugepages-1024kB/enabled=never, transparent_hugepage/hugepages-2048kB/enabled=never)
- `2026-12-08 13:45:54` E4_mthp_k617/size_4kB: END rc=0 in 25.5s, samples {'ok': 45}, vmstat {}
- `2026-12-08 13:45:54` E4_mthp_k617/size_16kB: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000, transparent_hugepage/enabled=madvise, transparent_hugepage/defrag=always, transparent_hugepage/use_zero_page=0, transparent_hugepage/hugepages-16kB/enabled=madvise, transparent_hugepage/hugepages-32kB/enabled=never, transparent_hugepage/hugepages-64kB/enabled=never, transparent_hugepage/hugepages-128kB/enabled=never, transparent_hugepage/hugepages-256kB/enabled=never, transparent_hugepage/hugepages-512kB/enabled=never, transparent_hugepage/hugepages-1024kB/enabled=never, transparent_hugepage/hugepages-2048kB/enabled=never)
- `2026-12-08 13:46:18` E4_mthp_k617/size_16kB: END rc=0 in 23.6s, samples {'ok': 45}, vmstat {}
- `2026-12-08 13:46:18` E4_mthp_k617/size_32kB: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000, transparent_hugepage/enabled=madvise, transparent_hugepage/defrag=always, transparent_hugepage/use_zero_page=0, transparent_hugepage/hugepages-16kB/enabled=never, transparent_hugepage/hugepages-32kB/enabled=madvise, transparent_hugepage/hugepages-64kB/enabled=never, transparent_hugepage/hugepages-128kB/enabled=never, transparent_hugepage/hugepages-256kB/enabled=never, transparent_hugepage/hugepages-512kB/enabled=never, transparent_hugepage/hugepages-1024kB/enabled=never, transparent_hugepage/hugepages-2048kB/enabled=never)
- `2026-12-08 13:46:41` E4_mthp_k617/size_32kB: END rc=0 in 23.1s, samples {'ok': 45}, vmstat {}
- `2026-12-08 13:46:41` E4_mthp_k617/size_64kB: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000, transparent_hugepage/enabled=madvise, transparent_hugepage/defrag=always, transparent_hugepage/use_zero_page=0, transparent_hugepage/hugepages-16kB/enabled=never, transparent_hugepage/hugepages-32kB/enabled=never, transparent_hugepage/hugepages-64kB/enabled=madvise, transparent_hugepage/hugepages-128kB/enabled=never, transparent_hugepage/hugepages-256kB/enabled=never, transparent_hugepage/hugepages-512kB/enabled=never, transparent_hugepage/hugepages-1024kB/enabled=never, transparent_hugepage/hugepages-2048kB/enabled=never)
- `2026-12-08 13:47:04` E4_mthp_k617/size_64kB: END rc=0 in 22.8s, samples {'ok': 45}, vmstat {}
- `2026-12-08 13:47:04` E4_mthp_k617/size_128kB: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000, transparent_hugepage/enabled=madvise, transparent_hugepage/defrag=always, transparent_hugepage/use_zero_page=0, transparent_hugepage/hugepages-16kB/enabled=never, transparent_hugepage/hugepages-32kB/enabled=never, transparent_hugepage/hugepages-64kB/enabled=never, transparent_hugepage/hugepages-128kB/enabled=madvise, transparent_hugepage/hugepages-256kB/enabled=never, transparent_hugepage/hugepages-512kB/enabled=never, transparent_hugepage/hugepages-1024kB/enabled=never, transparent_hugepage/hugepages-2048kB/enabled=never)
- `2026-12-08 13:47:27` E4_mthp_k617/size_128kB: END rc=0 in 23.0s, samples {'ok': 45}, vmstat {}
- `2026-12-08 13:47:27` E4_mthp_k617/size_256kB: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000, transparent_hugepage/enabled=madvise, transparent_hugepage/defrag=always, transparent_hugepage/use_zero_page=0, transparent_hugepage/hugepages-16kB/enabled=never, transparent_hugepage/hugepages-32kB/enabled=never, transparent_hugepage/hugepages-64kB/enabled=never, transparent_hugepage/hugepages-128kB/enabled=never, transparent_hugepage/hugepages-256kB/enabled=madvise, transparent_hugepage/hugepages-512kB/enabled=never, transparent_hugepage/hugepages-1024kB/enabled=never, transparent_hugepage/hugepages-2048kB/enabled=never)
- `2026-12-08 13:47:50` E4_mthp_k617/size_256kB: END rc=0 in 23.4s, samples {'ok': 45}, vmstat {}
- `2026-12-08 13:47:50` E4_mthp_k617/size_512kB: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000, transparent_hugepage/enabled=madvise, transparent_hugepage/defrag=always, transparent_hugepage/use_zero_page=0, transparent_hugepage/hugepages-16kB/enabled=never, transparent_hugepage/hugepages-32kB/enabled=never, transparent_hugepage/hugepages-64kB/enabled=never, transparent_hugepage/hugepages-128kB/enabled=never, transparent_hugepage/hugepages-256kB/enabled=never, transparent_hugepage/hugepages-512kB/enabled=madvise, transparent_hugepage/hugepages-1024kB/enabled=never, transparent_hugepage/hugepages-2048kB/enabled=never)
- `2026-12-08 13:48:14` E4_mthp_k617/size_512kB: END rc=0 in 23.9s, samples {'ok': 45}, vmstat {}
- `2026-12-08 13:48:14` E4_mthp_k617/size_1024kB: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000, transparent_hugepage/enabled=madvise, transparent_hugepage/defrag=always, transparent_hugepage/use_zero_page=0, transparent_hugepage/hugepages-16kB/enabled=never, transparent_hugepage/hugepages-32kB/enabled=never, transparent_hugepage/hugepages-64kB/enabled=never, transparent_hugepage/hugepages-128kB/enabled=never, transparent_hugepage/hugepages-256kB/enabled=never, transparent_hugepage/hugepages-512kB/enabled=never, transparent_hugepage/hugepages-1024kB/enabled=madvise, transparent_hugepage/hugepages-2048kB/enabled=never)
- `2026-12-08 13:48:38` E4_mthp_k617/size_1024kB: END rc=0 in 23.8s, samples {'ok': 45}, vmstat {}
- `2026-12-08 13:48:38` E4_mthp_k617/size_2048kB: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000, transparent_hugepage/enabled=madvise, transparent_hugepage/defrag=always, transparent_hugepage/use_zero_page=0, transparent_hugepage/hugepages-16kB/enabled=never, transparent_hugepage/hugepages-32kB/enabled=never, transparent_hugepage/hugepages-64kB/enabled=never, transparent_hugepage/hugepages-128kB/enabled=never, transparent_hugepage/hugepages-256kB/enabled=never, transparent_hugepage/hugepages-512kB/enabled=never, transparent_hugepage/hugepages-1024kB/enabled=never, transparent_hugepage/hugepages-2048kB/enabled=madvise)
- `2026-12-08 13:48:58` E4_mthp_k617/size_2048kB: END rc=0 in 19.8s, samples {'ok': 45}, vmstat {thp_fault_alloc: 11520}
- `2026-12-08 13:48:58` E3_khugepaged_k617/default_sleep10000_scan4096: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-08 13:51:01` E3_khugepaged_k617/default_sleep10000_scan4096: END rc=0 in 122.9s, samples {'ok': 36}, vmstat {thp_collapse_alloc: 112}
- `2026-12-08 13:51:01` E3_khugepaged_k617/sleep1000_scan4096: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=1000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-08 13:53:04` E3_khugepaged_k617/sleep1000_scan4096: END rc=0 in 123.0s, samples {'ok': 36}, vmstat {thp_collapse_alloc: 480}
- `2026-12-08 13:53:04` E3_khugepaged_k617/sleep100_scan4096: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=100, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-08 13:55:07` E3_khugepaged_k617/sleep100_scan4096: END rc=0 in 122.7s, samples {'ok': 36}, vmstat {thp_collapse_alloc: 4046}
- `2026-12-08 13:55:07` E3_khugepaged_k617/sleep100_scan65536: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=100, transparent_hugepage/khugepaged/pages_to_scan=65536, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-08 13:57:09` E3_khugepaged_k617/sleep100_scan65536: END rc=0 in 122.5s, samples {'ok': 36}, vmstat {thp_collapse_alloc: 4608}
- `2026-12-08 13:57:09` E3_khugepaged_k617/fast_maxptesnone256: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=100, transparent_hugepage/khugepaged/pages_to_scan=65536, transparent_hugepage/khugepaged/max_ptes_none=256, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-08 13:59:12` E3_khugepaged_k617/fast_maxptesnone256: END rc=0 in 122.5s, samples {'ok': 36}, vmstat {thp_collapse_alloc: 3072}
- `2026-12-08 13:59:12` E3_khugepaged_k617/fast_maxptesnone64: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=100, transparent_hugepage/khugepaged/pages_to_scan=65536, transparent_hugepage/khugepaged/max_ptes_none=64, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-08 14:01:14` E3_khugepaged_k617/fast_maxptesnone64: END rc=0 in 122.6s, samples {'ok': 36}, vmstat {thp_collapse_alloc: 3072}
- `2026-12-08 14:01:14` E3_khugepaged_k617/fast_maxptesnone0: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=100, transparent_hugepage/khugepaged/pages_to_scan=65536, transparent_hugepage/khugepaged/max_ptes_none=0, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-08 14:03:17` E3_khugepaged_k617/fast_maxptesnone0: END rc=0 in 122.7s, samples {'ok': 36}, vmstat {thp_collapse_alloc: 3072}
- `2026-12-08 14:03:17` E3_khugepaged_k617/fast_khdefrag0: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=100, transparent_hugepage/khugepaged/pages_to_scan=65536, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=0, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-08 14:05:20` E3_khugepaged_k617/fast_khdefrag0: END rc=0 in 122.7s, samples {'ok': 36}, vmstat {thp_collapse_alloc: 4608}
- `2026-12-08 14:05:20` E2_scaling_k617/regions_16: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-08 14:05:28` E2_scaling_k617/regions_16: END rc=0 in 8.5s, samples {'ok': 90}, vmstat {thp_fault_alloc: 480, thp_collapse_alloc: 510, thp_split_pmd: 34}
- `2026-12-08 14:05:28` E2_scaling_k617/regions_64: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-08 14:05:57` E2_scaling_k617/regions_64: END rc=0 in 29.0s, samples {'ok': 90}, vmstat {thp_fault_alloc: 1920, thp_collapse_alloc: 1950, thp_split_pmd: 16}
- `2026-12-08 14:05:57` E2_scaling_k617/regions_256: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-08 14:07:44` E2_scaling_k617/regions_256: END rc=0 in 106.9s, samples {'ok': 90}, vmstat {thp_fault_alloc: 7690, thp_collapse_alloc: 7715, thp_split_pmd: 19}
- `2026-12-08 14:07:44` E2_scaling_k617/regions_1024: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-08 14:14:44` E2_scaling_k617/regions_1024: END rc=0 in 419.9s, samples {'ok': 90}, vmstat {thp_fault_alloc: 30880, thp_collapse_alloc: 30767, thp_split_pmd: 38}
- `2026-12-08 14:14:44` E1_sweep_k617/matrix: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-08 14:31:35` E1_sweep_k617/matrix: END rc=0 in 1011.4s, samples {'ok': 800}, vmstat {thp_fault_alloc: 53597, thp_collapse_alloc: 38637, thp_split_pmd: 234}
- `2026-12-08 14:31:35` E1_sweep_k617/chase: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-08 14:43:21` E1_sweep_k617/chase: END rc=0 in 706.0s, samples {'ok': 800}, vmstat {thp_fault_alloc: 53851, thp_collapse_alloc: 38568, thp_split_pmd: 198}
- `2026-12-08 14:43:21` E1_sweep_k617/hash: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-08 14:57:31` E1_sweep_k617/hash: END rc=0 in 849.5s, samples {'ok': 800}, vmstat {thp_fault_alloc: 53586, thp_collapse_alloc: 38652, thp_split_pmd: 223}
- `2026-12-08 14:57:31` E1_sweep_k617/allocation: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-08 14:58:04` E1_sweep_k617/allocation: END rc=0 in 33.4s, samples {'ok': 100}, vmstat {thp_collapse_alloc: 30, thp_split_pmd: 9}
- `2026-12-08 14:58:04` Host THP / khugepaged / perf settings restored to original values.
- `2026-12-08 14:58:04` Study run finished.
- `2026-12-08 14:58:10` E8_bpf_fault: START, 150 runs (10 configs, 5 cases, 3 reps); compaction_proactiveness=0
- `2026-12-08 16:31:35` E8_bpf_fault: frag__interpose_bpf/fleetbench/r0 -> rc=error 3653.1s
- `2026-12-08 16:38:30` E8_bpf_fault: 25/150 done, 1 failures, 1.7 h elapsed, ETA 8.4 h
- `2026-12-08 17:33:10` E8_bpf_fault: clean__interpose_bpf/fleetbench/r0 -> rc=1 1905.4s
- `2026-12-08 17:51:06` E8_bpf_fault: 50/150 done, 2 failures, 2.9 h elapsed, ETA 5.8 h
- `2026-12-08 17:55:40` E8_bpf_fault: clean__never/fleetbench/r1 -> rc=1 68.2s
- `2026-12-08 18:29:00` E8_bpf_fault: 75/150 done, 3 failures, 3.5 h elapsed, ETA 3.5 h
- `2026-12-08 19:16:10` E8_bpf_fault: 100/150 done, 3 failures, 4.3 h elapsed, ETA 2.1 h
- `2026-12-08 19:58:51` E8_bpf_fault: 125/150 done, 3 failures, 5.0 h elapsed, ETA 1.0 h
- `2026-12-08 20:40:40` E8_bpf_fault: 150/150 done, 3 failures, 5.7 h elapsed, ETA 0.0 h
- `2026-12-08 20:40:40` Host THP / khugepaged / perf settings restored to original values.
- `2026-12-08 20:40:40` E8_bpf_fault: END, 150 runs, 3 failures, 5.7 h
- `2026-12-08 20:42:19` E8_bpf_fault: START, 150 runs (10 configs, 5 cases, 3 reps); compaction_proactiveness=0
- `2026-12-08 20:44:38` E8_bpf_fault: 25/150 done, 0 failures, 0.0 h elapsed, ETA 4.8 h
- `2026-12-08 20:46:33` E8_bpf_fault: 50/150 done, 0 failures, 0.1 h elapsed, ETA 3.5 h
- `2026-12-08 20:48:32` E8_bpf_fault: 75/150 done, 0 failures, 0.1 h elapsed, ETA 2.6 h
- `2026-12-08 20:48:32` E8_bpf_fault: 100/150 done, 0 failures, 0.1 h elapsed, ETA 1.7 h
- `2026-12-08 20:48:32` E8_bpf_fault: 125/150 done, 0 failures, 0.1 h elapsed, ETA 0.9 h
- `2026-12-08 20:48:32` E8_bpf_fault: 150/150 done, 0 failures, 0.1 h elapsed, ETA 0.0 h
- `2026-12-08 20:48:32` Host THP / khugepaged / perf settings restored to original values.
- `2026-12-08 20:48:32` E8_bpf_fault: END, 150 runs, 0 failures, 0.1 h
- `2026-12-08 20:49:11` E9_eager: START, 60 runs (4 configs, 5 cases, 3 reps); compaction_proactiveness=0
- `2026-12-08 21:32:01` E9_eager: 25/60 done, 0 failures, 0.7 h elapsed, ETA 1.0 h
- `2026-12-08 22:13:28` E9_eager: 50/60 done, 0 failures, 1.4 h elapsed, ETA 0.3 h
- `2026-12-08 22:33:06` Host THP / khugepaged / perf settings restored to original values.
- `2026-12-08 22:33:06` E9_eager: END, 60 runs, 0 failures, 1.7 h
- `2026-12-08 22:33:13` Study run started: experiments ['E10', 'E11']; originals journaled to `host_original.json`
- `2026-12-08 22:33:13` E10_alloc/regions_256: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-08 22:33:20` E10_alloc/regions_256: END rc=0 in 6.6s, samples {'ok': 20}, vmstat {thp_fault_alloc: 676, thp_collapse_alloc: 4}
- `2026-12-08 22:33:20` E10_alloc/regions_1024: START (transparent_hugepage/khugepaged/scan_sleep_millisecs=10000, transparent_hugepage/khugepaged/pages_to_scan=4096, transparent_hugepage/khugepaged/max_ptes_none=511, transparent_hugepage/khugepaged/defrag=1, transparent_hugepage/khugepaged/alloc_sleep_millisecs=60000)
- `2026-12-08 22:33:47` E10_alloc/regions_1024: END rc=0 in 26.8s, samples {'ok': 20}, vmstat {thp_fault_alloc: 2643}
- `2026-12-08 22:35:19` E11_threads: rep 1/3 done (48 rows) -> thp_study/results/E11_threads/pop_bench.csv
- `2026-12-08 22:36:50` E11_threads: rep 2/3 done (96 rows) -> thp_study/results/E11_threads/pop_bench.csv
- `2026-12-08 22:38:22` E11_threads: rep 3/3 done (144 rows) -> thp_study/results/E11_threads/pop_bench.csv
- `2026-12-08 22:38:22` Host THP / khugepaged / perf settings restored to original values.
- `2026-12-08 22:38:22` Study run finished.
- `2026-12-08 22:38:22` E10_external: START, 48 runs (8 configs, 5 cases, 3 reps); compaction_proactiveness=0
- `2026-12-08 23:00:08` E10_external: 25/48 done, 0 failures, 0.4 h elapsed, ETA 0.3 h
- `2026-12-08 23:21:38` Host THP / khugepaged / perf settings restored to original values.
- `2026-12-08 23:21:38` E10_external: END, 48 runs, 0 failures, 0.7 h
- `2026-12-08 23:21:38` E11_external: START, 36 runs (12 configs, 5 cases, 3 reps); compaction_proactiveness=0
- `2026-12-09 00:00:41` E11_external: 25/36 done, 0 failures, 0.7 h elapsed, ETA 0.3 h
- `2026-12-09 00:17:18` Host THP / khugepaged / perf settings restored to original values.
- `2026-12-09 00:17:18` E11_external: END, 36 runs, 0 failures, 0.9 h
- `2026-12-09 09:33:08` E8perf_clean: START, 75 runs (10 configs, 5 cases, 3 reps, filtered); compaction_proactiveness=0
- `2026-12-09 10:14:39` E8perf_clean: 25/75 done, 0 failures, 0.7 h elapsed, ETA 1.4 h
- `2026-12-09 10:56:10` E8perf_clean: 50/75 done, 0 failures, 1.4 h elapsed, ETA 0.7 h
- `2026-12-09 11:37:39` E8perf_clean: 75/75 done, 0 failures, 2.1 h elapsed, ETA 0.0 h
- `2026-12-09 11:37:39` Host THP / khugepaged / perf settings restored to original values.
- `2026-12-09 11:37:39` E8perf_clean: END, 75 runs, 0 failures, 2.1 h
