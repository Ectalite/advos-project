== Benchmark Results

This section summarises the first THP study (`thp_study/`, run on 2026-12-07). The raw data is in `thp_study/data/samples.csv`, and the detailed report is in `thp_study/REPORT.md`.

=== Setup and scope

- *Host:* Intel Xeon Platinum 8276L (Cascade Lake, 16 vCPU), 31 GiB RAM, no swap, Linux 6.8.0. The default huge page size is 2 MiB.
- *Workloads:* the project's own C kernels. The study did *not* run the benchmarks chosen in the previous section.
  - `matrix`: a sequential scan.
  - `chase`: pointer chasing.
  - `hash`: hash table lookups. Its code reads a slot before writing it.
  - `allocation`: many small `malloc`/`free` calls, using glibc.
- *Access patterns,* on a 512 MiB working set (256 regions of 2 MiB):
  - `dense`: every page is touched.
  - `random`: every page is touched, in random order.
  - `sparse`: only 4 pages per 2 MiB region are touched.
  - `phase`: every page is filled once, then only 4 pages per region are reused.
- *Policies compared:*
  - `disabled`: 4 KiB pages only.
  - `always`: huge pages are allocated when a page is first touched.
  - `khugepaged`: the kernel's background thread merges small pages into huge pages later.
  - `selective`: our first prototype. It intercepts page faults with `userfaultfd` and calls `MADV_COLLAPSE` on dense regions.
- *Method:* 3,553 samples, all successful. Each sample is a fresh process pinned to one CPU. Each configuration was run 5 times in shuffled order, and we report the median.
- *Experiments:* E1 sweeps all settings. E2 varies the working-set size. E3 tunes `khugepaged`. E4 tests multi-size THP (mTHP).

#block(inset: 8pt, stroke: 0.5pt, radius: 4pt)[
  *Important.* These kernels are simplified versions of real access patterns. `chase` behaves like GUPS or btree lookups, `hash` like Redis key lookups, `matrix` like a STREAM-style scan, and `allocation` like Fleetbench's allocator tests. The results explain _mechanisms_. They do not yet show the effect on real applications: that still requires the runs on Redis, Fleetbench, GraphBench, GAPBS and GUPS.
]

=== `enabled`: large gains on dense data, large losses on sparse data

#figure(
  table(
    columns: 4,
    align: (left, center, center, center),
    table.header([*Workload*], [*Steady state, `disabled` → `always`*], [*dTLB miss rate*], [*Filling memory (ms)*]),
    [chase · dense],  [188.8 → 128.1 ms (−32%)], [11.1% → 2.9%], [287 → 171],
    [chase · random], [210.5 → 119.1 ms (−43%)], [11.1% → 2.6%], [291 → 176],
    [hash · dense],   [100.9 → 70.1 ms (−31%)],  [6.3% → 1.0%],  [612 → 320],
    [hash · random],  [111.6 → 74.5 ms (−33%)],  [6.3% → 1.0%],  [624 → 394],
    [matrix · dense], [886 → 822 ms (−7%)],      [≈ 0],          [330 → 212],
    [matrix · random],[1083 → 942 ms (−13%)],    [0.1% → 0.01%], [342 → 232],
  ),
  caption: [E1, 512 MiB, `defrag=always`, `use_zero_page=0`, median of 5 runs.],
)

#figure(image("thp_study/plots/E1_steady_per_op_by_policy.png", width: 90%), caption: [Steady-state time per operation for each policy (E1).])

*Remarks.*
- *The gain follows the dTLB miss rate.* Workloads that wait on memory latency (`chase`, `hash`) gain about 30–43%. The sequential `matrix` gains only 7–13%, because the hardware prefetcher already hides most of the address-translation cost. We expect GUPS and GAPBS to behave like `chase`, and STREAM like `matrix`.
- *Filling memory is 36–48% cheaper* with huge pages: one page fault per 2 MiB instead of 512. This matters for short-lived processes and for workloads that allocate often.
- *Sparse data is the worst case.* Under `always`, each region where only 4 pages are touched still gets a whole 2 MiB page. On `chase · sparse`, memory use (RSS) grows from 5.8 to 514 MiB (88×), and the total runtime from 3.3 to 199 ms (60×). Almost all of that time is spent zeroing huge pages. This is the cost Redis users avoid by disabling THP.

#figure(image("thp_study/plots/E1_memory_footprint.png", width: 85%), caption: [Memory use (RSS) per policy and pattern: the sparse pattern under `always` uses 88× more memory.])

=== Working-set size (E2)

#figure(
  table(
    columns: 5,
    align: center,
    table.header([*Working set*], [*32 MiB*], [*128 MiB*], [*512 MiB*], [*2 GiB*]),
    [`disabled` (ns/op)], [55.2], [99.7], [111.0], [124.2],
    [`always` (ns/op)],   [31.5], [82.7], [96.2],  [100.9],
    [Gain],               [−43%], [−17%], [−13%],  [−19%],
  ),
  caption: [E2, `chase · dense`, steady-state time per operation.],
)

*Remarks.*
- *The gain is largest at 32 MiB*, where the data almost fits in the 38.5 MB L3 cache. There, page-table walks are the main cost left, so removing them saves the most.
- *At 2 GiB the gain is still 19%.* With 2 MiB pages, 2 GiB needs 1,024 TLB entries, which should still fit in Cascade Lake's second-level TLB (1,536 entries, shared by 4 KiB and 2 MiB pages). So the smaller gain is probably due to DRAM latency rather than running out of TLB entries. This is our interpretation and has not been measured.
- *Huge page allocations can fail even on a nearly empty machine.* At 2 GiB, the kernel fell back to 4 KiB pages 723 times (`thp_fault_fallback`). Running GAPBS at large `-g` values should show this more clearly.
- *The working-set size is a parameter our policy must handle.* The benefit does not shrink steadily: here it is −43% at 32 MiB, −13% at 512 MiB and −19% at 2 GiB. This is why GAPBS, whose size we can set freely, is a useful reference workload.

=== `use_zero_page` and code that reads before it writes

`hash` reads each slot before writing it, so the first fault in each region is a read fault.

- *With `use_zero_page=1`,* that read maps the shared huge zero page. The next write breaks it up and falls back to 4 KiB pages (25,646 `thp_split_pmd` events). So `always` gives *no* huge pages at all: dense, random and phase runs are 1.4–1.7× slower.
- *On sparse data the same setting is a 25× win,* because nothing is ever zeroed (time ratio 0.035).
- *With `use_zero_page=0`,* a read fault allocates a real huge page.
- *`matrix` and `chase`* write first, so they are not affected (±4%).

*Remark.* A small detail of the application code (read first or write first) changes the result completely. Redis (looking up a key before setting it) and hash tables in general can be read-first, so when interpreting the real workloads we must check how they first touch their memory.

=== `defrag`: no effect so far

#figure(image("thp_study/plots/E1_defrag_effect_heatmap.png", width: 80%), caption: [Runtime for each `defrag` mode relative to `defrag=always` (E1).])

- *All five modes* are within ±5% of `defrag=always`. The run-to-run noise is 3–6%.
- *The machine had 26 GiB free,* so huge page allocations never needed compaction, and `defrag` never had anything to decide.
- *This does not show that `defrag` is unimportant.* It shows that this test could not measure it.
- *E5 (re-running under fragmented memory)* is ready (`run_fragmented.py`, `fragmenter.c`), but no results are in the folder yet. It also turns off the kernel's proactive compaction (`compaction_proactiveness`), which would otherwise rebuild free 2 MiB blocks within seconds and hide the effect.

=== `khugepaged` settings (E3)

#figure(
  table(
    columns: 4,
    align: (left, center, center, center),
    table.header([*Setting*], [*Merged in 3 s (dense)*], [*chase dense (ns/op)*], [*Sparse RSS*]),
    [default: 10 s / 4096 pages], [0 MiB],   [121], [5.8 MiB],
    [1 s / 4096],                 [48 MiB],  [115], [53 MiB],
    [100 ms / 4096],              [448 MiB], [98],  [434 MiB],
    [100 ms / 65536 ("fast")],    [512 MiB], [99],  [514 MiB],
    [fast + `max_ptes_none` ≤ 256], [512 MiB], [94–96], [5.8 MiB],
  ),
  caption: [E3: `scan_sleep_millisecs` / `pages_to_scan`, then `max_ptes_none`.],
)

*Remarks.*
- *With the default settings, `khugepaged` does nothing* for processes that run less than about 10 s. This is why the `khugepaged` policy gave the same results as `disabled` in E1. Benchmarks that run for minutes (Redis, GAPBS) can show a different picture than our short kernels.
- *`max_ptes_none` decides whether sparse regions get merged.* At 511 (the default), a region with only 4 touched pages is still merged into a huge page, so memory use grows. At ≤ 256, sparse regions are skipped, and dense regions still get all their benefit. In practice it acts as a density threshold, which is the basic rule our policy needs.
- *Merging sparse regions made `chase` slower* (50 → 91 ns/op), even though dTLB misses went down. The same thing happens with mTHP (next subsection). So "fewer TLB misses" does not always mean "faster".

=== Multi-size THP (mTHP, E4)

#figure(image("thp_study/plots/E4_mthp_sizes.png", width: 90%), caption: [Effect of each mTHP size from 16 KiB to 2 MiB (E4).])

*Remarks.*
- *On x86, sizes below 2 MiB mostly make page faults cheaper.* Filling memory for `chase · dense` costs 2.1 µs per page at 4 KiB and 1.3 µs at 32 KiB. But steady-state time barely changes (116 → 108 ns/op), and the dTLB miss rate stays at 11% for every size below 2 MiB. Only at 2 MiB does a page skip one level of the page table, and the time drops to 95 ns/op.
- *This can be different on ARM.* ARM can map a block of contiguous pages (for example 64 KiB) with one TLB entry, so mTHP may reduce TLB misses there. If we use AWS Graviton, E4 should be repeated on it.
- *On sparse data, memory use grows with the page size:* 5.8 → 18 → 34 → 66 → 130 → 258 → 514 MiB.
- *Sparse `chase` gets slower from 64 KiB upwards* (35 → ≈100 ns/op). A possible explanation: inside a large page, the touched pages sit at the same aligned offsets, so they compete for the same cache sets. This could be confirmed with `perf` cache-miss counters.
- *`hash` is unchanged from 16 KiB to 1 MiB,* because mTHP pages are allocated only on write faults. At 2 MiB it becomes 23% faster (67.6 → 52.4 ns/op).

=== The `selective` prototype

- *It handles sparse data correctly:* memory use stays at 6 MiB, while `always` and `khugepaged` (with `max_ptes_none=511`) use 514 MiB.
- *On dense data it is as fast as `always`* (chase 127 vs 128 ms, hash 71 vs 70 ms).
- *Filling memory is 4.5–7.7× more expensive:* about 10–15 µs per 4 KiB page, against 1.3–2.4 µs for the kernel's own page faults. Each first touch goes through the `userfaultfd` handler, followed by a synchronous `MADV_COLLAPSE`. On the `phase` pattern, the total runtime is 1.3 s, against 0.19 s for `always`.
- *On random data it is slower than both baselines* (chase 287 ms vs 211 for `disabled` and 119 for `always`). In E1, there were 2,166 failed merges over 65 samples.
- *Merge success varies between runs.* The E2 2 GiB run was repeated. In the first run, huge pages covered only about 94% of `selective · random`, compared with 100% in the repeat. Measuring the coverage (`AnonHugePages`) in every run is therefore necessary.

*Remark.* The rule for deciding which regions to merge works. The way it is done, with a user-space fault handler and a synchronous merge, costs too much.

=== Allocator churn

`allocation` (many small glibc `malloc`/`free` calls) is within 1% under every setting, and `AnonHugePages` stays at 0 even with `enabled=always`. glibc serves these small requests from heap areas that are never aligned to 2 MiB, so the kernel never gets a chance to use a huge page. This confirms why Fleetbench must be run with TCMalloc, which groups its memory into huge pages itself. Here we did not run a TCMalloc comparison, because the library was not available.

=== Memory that is no longer used

With the `phase` pattern, a process fills 512 MiB and then uses only 4 pages per region. Under every policy, the full 514 MiB stays allocated: nothing splits the unused huge pages or gives them back. The kernel option for this (`shrink_underused`) does not exist on Linux 6.8. A complete policy should also split and reclaim huge pages that are no longer used, not only decide when to create them.

=== Takeaways for our policy

+ *Create huge pages based on density.* The rule "touched pages ≥ 50% of the region" (`max_ptes_none` ≤ 256) kept all the gains on dense data and avoided all the memory waste on sparse data.
+ *Act early.* By default, `khugepaged` reacts in about 10 s, which is too late for short processes. Huge pages allocated at fault time also make filling memory 36–48% cheaper.
+ *Avoid a slow mechanism.* Handling faults in user space costs 4.5–7.7× more when filling memory. A kernel-side counter or an asynchronous merge would remove most of that cost.
+ *Handle random access separately.* Merges failed most often in this case.
+ *Also split and reclaim huge pages that are no longer used* (the `phase` pattern).
+ *Account for how the code first touches memory.* Reading before writing interacts with `use_zero_page` and with mTHP.
+ *Measure `defrag` under fragmented memory* (E5) before deciding anything about compaction.

=== Next steps

- Run E5 and add its results here.
- Run the real workloads (Redis, Fleetbench with TCMalloc, GraphBench) and the reference workloads (GAPBS, GUPS) with the same settings.
- Measure the latency percentiles of Redis during `fork()`. None of the current kernels uses `fork()`, so `max_ptes_shared` and the copy-on-write cost are still untested.
- Repeat E4 (mTHP) on ARM, to see whether contiguous mappings change the result.
