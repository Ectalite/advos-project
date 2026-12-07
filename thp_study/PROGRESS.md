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
