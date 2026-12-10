== Experiments

The study is split into thirteen experiments, E1 to E13. Each one changes one group of THP settings and keeps everything else fixed, so that every effect can be traced to a single cause. E1–E5 and E7 use the project's own C kernels (`matrix`, `chase`, `hash`, `allocation`) on a 512 MiB working set, unless stated otherwise. E6 uses the external benchmarks. E1–E7 ran on the distribution kernel (Linux 6.8). E8–E11 ran on a patched Linux 6.17 that provides bpf_fault, a way to handle page faults with a BPF program inside the kernel; they study our handler itself. Finally, the most recent stable kernel (Linux 7.3.8, without bpf_fault) was used to repeat part of the study (K73) and for E12, which tests a feature added in Linux 7.2. E13 went back to Linux 6.8 to tune and improve our own handler.

/ E1 — Full sweep: the baseline experiment. It runs every combination of policy (`disabled`, `always`, `khugepaged`, `selective`), access pattern (`dense`, `sparse`, `random`, `phase`), `defrag` mode (5) and `use_zero_page` (0 or 1) on the `matrix`, `chase` and `hash` kernels, plus the `allocation` kernel. It answers: _when do huge pages help, and when do they hurt?_

/ E2 — Working-set size: runs `disabled`, `always` and `selective` on working sets of 32 MiB, 128 MiB, 512 MiB and 2 GiB. It answers: _how does the gain change as the data stops fitting in the caches and the TLB?_

/ E3 — `khugepaged` settings: changes how often and how far the background thread scans (`scan_sleep_millisecs`, `pages_to_scan`), how sparse a region it may still merge (`max_ptes_none`), and whether it may compact (`khugepaged/defrag`). Each run then waits 3 s to give the thread time to act. It answers: _can merging later, in the background, replace allocating huge pages at fault time?_

/ E4 — Multi-size THP (mTHP): enables one page size at a time, from 16 KiB to 2 MiB, against a 4 KiB baseline. It answers: _do sizes between 4 KiB and 2 MiB give part of the gain at a lower memory cost?_

/ E5 — Fragmentation: repeats the `defrag` comparison on memory deliberately fragmented by a helper program, so that a huge page can only be obtained by compaction. It uses a 2 GiB working set and compares against the same runs on clean memory. It answers: _what does `defrag` do when free 2 MiB blocks are rare?_

/ E6 — External benchmarks: runs GUPS, GAPBS, Redis, Fleetbench and a GraphBench model, unmodified, under every `enabled` and `defrag` mode, each mTHP size, with and without opt-in, and on clean and fragmented memory. Our handler is applied through a library loaded before the program (`LD_PRELOAD`). It answers: _do the effects seen on the kernels hold for real applications?_

/ E7 — Reclaim: tests the new `selective_reclaim` policy, which gives back huge pages that are no longer used. It adds a `partial` pattern (half of each region used), uses a temporary swap file, and varies how long a region must stay unused before it is reclaimed. It answers: _can memory that was merged into huge pages, then left unused, be returned without losing the gain?_

/ E8 — bpf_fault backend: runs the external benchmarks with a second version of our handler, which counts first touches in a BPF program inside the kernel instead of in a `userfaultfd` thread. Its clean-memory configurations were run a second time with hardware counters (E8perf). Before that, E1–E4 and the E6 baselines were repeated on 6.17 (named K617) to measure the effect of the kernel change alone. It answers: _how much of the handler's cost comes from handling faults in user space?_

/ E9 — Handler without its policy: repeats E8's handler runs with the density threshold set to 1 page, so every region is merged on its first fault. It answers: _what does the density rule cost, and what does it buy?_

/ E10 — Allocator: compares glibc with TCMalloc, on the `allocation` kernel and on GUPS and GAPBS. It answers: _does the memory allocator decide whether a program can get huge pages?_

/ E11 — Threads: fills 1 GiB with 1, 2, 4 and 8 threads using a small test program (`pop_bench`), and runs GAPBS with 1–8 threads. It also measures how long promotion continues after the memory is filled. It answers: _does our handler scale with the number of threads?_

/ K73 — Newest kernel: repeats E1, E3, E4 and the clean-memory external benchmarks (`never`, `always`, opt-in, `selective`) on Linux 7.3.8. It answers: _do our conclusions still hold on the current kernel?_

/ E12 — `khugepaged` merging into mTHP sizes: since Linux 7.2, `khugepaged` can merge small pages into 16 KiB–1 MiB pages, not only 2 MiB. E12 enables one size at a time, on Linux 7.3.8, with E3's fast scanning settings. It answers: _can the kernel's background thread merge only the parts of a region that are actually used?_

/ E13 — Promotion thresholds: a grid search over the two thresholds of our handler (touched pages, contiguous run) on `chase` and `matrix`, with new access patterns that use only part of each region. Two follow-ups test improvements to the handler: a promotion that starts earlier when every region fills at once (E13b), and retrying merges that fail, plus a new rule for giving memory back (E13c). It answers: _which thresholds work best, and can the handler's weak points be fixed?_

#figure(
  table(
    columns: 3,
    align: (center, left, right),
    table.header([*Exp.*], [*What varies*], [*Samples*]),
    [E1], [all settings: policy × pattern × `defrag` × `use_zero_page`], [2,500],
    [E2], [working-set size, 32 MiB to 2 GiB], [360],
    [E3], [`khugepaged` settings], [288],
    [E4], [multi-size THP (mTHP), 16 KiB to 2 MiB], [405],
    [E5], [`defrag` on clean vs fragmented memory], [440],
    [E6], [external benchmarks under every THP configuration], [438 runs],
    [E7], [reclaiming unused huge pages (`selective_reclaim`)], [370],
    [E8], [handler in the kernel (bpf_fault, Linux 6.17)], [150 + 75 runs],
    [E9], [handler without its density rule], [60 runs],
    [E10], [glibc vs TCMalloc], [48 runs + 40],
    [E11], [1 to 8 threads], [36 runs + 144],
    [K73], [E1, E3, E4 and E6 (clean) on Linux 7.3.8], [3,193 + 60 runs],
    [E12], [`khugepaged` merging into mTHP sizes (Linux 7.3.8)], [336],
    [E13], [promotion thresholds and handler improvements (Linux 6.8)], [9,360 + 1,800 + 2,400],
  ),
  caption: [Experiments of the study. E1–E7 ran on Linux 6.8, E8–E11 on Linux 6.17 with bpf_fault, K73 and E12 on Linux 7.3.8, E13 on Linux 6.8. "Runs" are external-benchmark runs; the other numbers are kernel or `pop_bench` samples.],
)

== Benchmark Results

This section summarises the THP study (`thp_study/`, run from 2026-12-07 to 2026-12-10). The raw data is in `thp_study/data/samples.csv`, and the detailed report is in `thp_study/REPORT.md`.

=== Setup and scope

- *Host:* Intel Xeon Platinum 8276L (Cascade Lake, 16 vCPU), 31 GiB RAM, no swap. E1–E7 ran on Linux 6.8.0, E8–E11 on `6.17.0-bpf-fault+`, K73 and E12 on Linux 7.3.8, E13 on Linux 6.8.0 (a newer patch release, -155). The default huge page size is 2 MiB.
- *The machine is a virtual machine (KVM).* The TLB benefit of a huge page in the guest also depends on how the hypervisor backs that memory, which we cannot see or control. On real hardware, the TLB gains could be larger.
- *Two kinds of workloads:*
  - *E1–E5 and E7:* the project's own C kernels.
    - `matrix`: a sequential scan.
    - `chase`: pointer chasing.
    - `hash`: hash table lookups. Its code reads a slot before writing it.
    - `allocation`: many small `malloc`/`free` calls, using glibc.
  - *E6:* the five external benchmarks chosen in the previous section (GUPS, GAPBS, Redis, Fleetbench and a GraphBench model), run unmodified.
- *Access patterns for the kernels,* on a 512 MiB working set (256 regions of 2 MiB):
  - `dense`: every page is touched.
  - `random`: every page is touched, in random order.
  - `sparse`: only 4 pages per 2 MiB region are touched.
  - `phase`: every page is filled once, then only 4 pages per region are reused.
  - `partial` (E7 only): the first half of every region is used.
- *Policies compared:*
  - `disabled`: 4 KiB pages only.
  - `always`: huge pages are allocated when a page is first touched.
  - `khugepaged`: the kernel's background thread merges small pages into huge pages later.
  - `selective`: our prototype. It intercepts page faults with `userfaultfd` and calls `MADV_COLLAPSE` on dense regions.
  - `selective_reclaim` (new): `selective`, plus a thread that gives back unused huge pages (E7).
- *Method:*
  - *Kernels:* 4,363 samples, all successful. Each sample is a fresh process pinned to one CPU. Each configuration was run 5 times (3 for E3) in shuffled order, and we report the median.
  - *External benchmarks:* 438 runs in E6 and 369 in E8–E11, all successful, with 3 repetitions per configuration.
  - *Comparisons stay within one kernel:* E8–E11 are compared only with each other, never with E1–E7.
- *Experiments:* E1–E11, described in the previous section.

#block(inset: 8pt, stroke: 0.5pt, radius: 4pt)[
  *How to read this section.* The kernels (E1–E5, E7) are simplified access patterns. They explain _mechanisms_: `chase` behaves like GUPS or btree lookups, `hash` like Redis key lookups, `matrix` like a STREAM-style scan, and `allocation` like Fleetbench's allocator tests. E6 shows the effect on _real applications_, and our conclusions about which policy to build rely on it first.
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
- *The gain follows the dTLB miss rate.* Workloads that wait on memory latency (`chase`, `hash`) gain about 30–43%. The sequential `matrix` gains only 7–13%, because the hardware prefetcher already hides most of the address-translation cost. E6 confirms this on real programs: GUPS and PageRank gain the most.
- *Filling memory is 36–48% cheaper* with huge pages: one page fault per 2 MiB instead of 512. This matters for short-lived processes and for workloads that allocate often.
- *Sparse data is the worst case.* Under `always`, each region where only 4 pages are touched still gets a whole 2 MiB page. On `chase · sparse`, memory use (RSS) grows from 5.8 to 514 MiB (88×), and the total runtime from 3.3 to 199 ms (60×). Almost all of that time is spent zeroing huge pages.

#figure(image("thp_study/plots/E1_memory_footprint.png", width: 85%), caption: [Memory use (RSS) per policy and pattern: the sparse pattern under `always` uses 88× more memory.])

=== Working-set size (E2)

#figure(
  table(
    columns: 5,
    align: center,
    table.header([*Working set*], [*32 MiB*], [*128 MiB*], [*512 MiB*], [*2 GiB*]),
    [`disabled` (ns/op)], [55.2], [99.7], [111.0], [120.5],
    [`always` (ns/op)],   [31.5], [82.7], [96.2],  [102.8],
    [Gain],               [−43%], [−17%], [−13%],  [−15%],
  ),
  caption: [E2, `chase · dense`, steady-state time per operation. The 2 GiB point is from the re-run.],
)

*Remarks.*
- *The gain is largest at 32 MiB*, where the data almost fits in the 38.5 MB L3 cache. There, page-table walks are the main cost left, so removing them saves the most.
- *At 2 GiB the gain is still 15%.* With 2 MiB pages, 2 GiB needs 1,024 TLB entries, which should still fit in Cascade Lake's second-level TLB (1,536 entries, shared by 4 KiB and 2 MiB pages). So the smaller gain is probably due to DRAM latency rather than running out of TLB entries. This is our interpretation and has not been measured.
- *Other processes on the machine affect the result.* The first 2 GiB run happened while another process briefly used 23 GiB on the host. That run had 723 fallbacks to 4 KiB pages, 2,096 failed merges, and up to 12.5% less huge page coverage for `selective`. In the re-run, every huge page allocation succeeded. A policy must therefore expect huge page allocations to fail sometimes, even on a machine that is usually idle.

=== `use_zero_page` and code that reads before it writes

`hash` reads each slot before writing it, so the first fault in each region is a read fault.

- *With `use_zero_page=1`,* that read maps the shared huge zero page. The next write breaks it up and falls back to 4 KiB pages (25,646 `thp_split_pmd` events). So `always` gives *no* huge pages at all: dense, random and phase runs are 1.4–1.7× slower.
- *On sparse data the same setting is a 25× win,* because nothing is ever zeroed (time ratio 0.035).
- *With `use_zero_page=0`,* a read fault allocates a real huge page.
- *`matrix` and `chase`* write first, so they are not affected (±4%).

*This only holds for Linux 6.8.* On 6.17 and 7.3, a write to the huge zero page allocates a new huge page instead of breaking it up (about 250 `thp_split_pmd` events instead of 25,646). `use_zero_page=1` then behaves like `=0`: `hash` gets 512 MiB of huge pages on every pattern, the penalty on dense data disappears (76.1 → 52.3 ns/op), and so does the gain on sparse data (27.9 → 52.2 ns/op). On recent kernels, this setting no longer protects read-mostly sparse data from memory waste.

*Remark.* A small detail of the application code (read first or write first) changes the result completely. In E6, however, `use_zero_page=1` changed nothing measurable (GUPS 1.57 against 1.44, everything else within ±5%), because none of the real programs reads large untouched areas first. The effect is real but rare.

=== `defrag` on clean and fragmented memory (E1, E5)

*On clean memory (E1),* all five `defrag` modes are within ±5% of `defrag=always`, which is inside the run-to-run noise (3–6%). With 26 GiB free, huge page allocations never needed compaction.

*On fragmented memory (E5),* a helper program first fills all free RAM with 4 KiB pages and frees every other one. About 15.5 GiB is then free, but at most 10 MiB of it is in blocks of 2 MiB or more, so a huge page can only be obtained by *compaction* (moving pages to rebuild a free 2 MiB block). The kernel's background compaction was turned off; otherwise it rebuilds about 1.4 GiB of free 2 MiB blocks within 10 s and hides the effect.

#figure(
  table(
    columns: 5,
    align: (left, center, center, center, center),
    table.header([*`defrag`*], [*Huge page coverage*], [*Compaction stalls*], [*chase dense: filling / steady*], [*chase random: steady*]),
    [clean memory (any mode)], [99.9%], [0],     [1.31 µs / 103 ns], [110 ns],
    [`always`],                [95.6%], [1,115], [2.50 µs / 104 ns], [108 ns],
    [`madvise`],               [95.3%], [1,114], [2.51 µs / 106 ns], [108 ns],
    [`defer+madvise`],         [95.8%], [1,107], [2.49 µs / 104 ns], [108 ns],
    [`defer`],                 [0.4%],  [0],     [2.23 µs / 113 ns], [135 ns],
    [`never`],                 [0.0%],  [0],     [2.08 µs / 111 ns], [139 ns],
    [4 KiB pages (`disabled`)],[0%],    [0],     [2.07 µs / 115 ns], [138 ns],
  ),
  caption: [E5, `always` policy, 2 GiB working set, fragmented memory unless stated, median of 5 runs.],
)

#figure(image("thp_study/plots/E5_defrag_fragmented.png", width: 90%), caption: [E5: effect of `defrag` on clean and fragmented memory.])

*Remarks.*
- *On fragmented memory, `defrag` decides whether huge pages exist at all.* The three modes that compact immediately (`always`, `madvise`, `defer+madvise`) keep about 95% coverage and the full steady-state gain. They pay with about 1,100 compaction stalls per 2 GiB, which makes filling memory 70–90% more expensive than on clean memory, and about 20% more expensive than with 4 KiB pages.
- *`defer` behaves like `never`.* It only wakes the background compaction thread, which we had turned off. It would help only long-running processes on a machine where background compaction is on.
- *The cost of losing huge pages is clear on random access:* `chase · random` is 29% slower with `never` than with compaction (139 against 108 ns).
- *`selective` ignores `defrag`,* because `MADV_COLLAPSE` always compacts immediately. It keeps about 94% coverage in every mode, but its weakness on random data gets worse (`chase` 270 → 285 ns).
- *Fragmentation also has an effect unrelated to the TLB.* With huge pages off, `matrix · dense` is still 8% slower on fragmented memory (608 → 656 ns), with almost no TLB misses. The scattered physical pages are the likely cause.
- *Caveat:* this fragmentation is synthetic and fully movable. On a real machine, some kernel memory cannot be moved, so compaction can be harder.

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
- *With the default settings, `khugepaged` does nothing* for processes that run less than about 10 s. This is why the `khugepaged` policy gave the same results as `disabled` in E1. In E6 on fragmented memory, the "fast" setting recovered part of the GUPS gain (1.24×), so faster scanning is also useful there.
- *`max_ptes_none` decides whether sparse regions get merged.* At 511 (the default), a region with only 4 touched pages is still merged into a huge page, so memory use grows. At ≤ 256, sparse regions are skipped, and dense regions still get all their benefit. In practice it acts as a density threshold, which is the basic rule our policy needs.
- *Merging sparse regions made `chase` slower* (50 → 91 ns/op), even though dTLB misses went down. The same thing happens with mTHP (next subsection). So "fewer TLB misses" does not always mean "faster".

=== Multi-size THP (mTHP, E4)

#figure(image("thp_study/plots/E4_mthp_sizes.png", width: 90%), caption: [Effect of each mTHP size from 16 KiB to 2 MiB (E4).])

*Remarks.*
- *On x86, sizes below 2 MiB mostly make page faults cheaper.* Filling memory for `chase · dense` costs 2.1 µs per page at 4 KiB and 1.3 µs at 32 KiB. But steady-state time barely changes (116 → 108 ns/op), and the dTLB miss rate stays at 11% for every size below 2 MiB. Only at 2 MiB does a page skip one level of the page table, and the time drops to 95 ns/op.
- *E6 confirms this on real programs:* mTHP sizes give at most a few percent, except GraphSAGE (−6 to −21%). PageRank even gets 10–16% *slower* with 16–256 KiB pages.
- *This can be different on ARM.* ARM can map a block of contiguous pages (for example 64 KiB) with one TLB entry, so mTHP may reduce TLB misses there. If we use AWS Graviton, E4 should be repeated on it.
- *On sparse data, memory use grows with the page size:* 5.8 → 18 → 34 → 66 → 130 → 258 → 514 MiB.
- *Sparse `chase` gets slower from 64 KiB upwards* (35 → ≈100 ns/op). A possible explanation: inside a large page, the touched pages sit at the same aligned offsets, so they compete for the same cache sets. This could be confirmed with `perf` cache-miss counters.
- *`hash` is unchanged from 16 KiB to 1 MiB,* because mTHP pages are allocated only on write faults. At 2 MiB it becomes 23% faster (67.6 → 52.4 ns/op).

=== The `selective` prototype on the kernels

- *It handles sparse data correctly:* memory use stays at 6 MiB, while `always` and `khugepaged` (with `max_ptes_none=511`) use 514 MiB.
- *On dense data it is as fast as `always`* (chase 127 vs 128 ms, hash 71 vs 70 ms).
- *Filling memory is 4.5–7.7× more expensive:* about 10–15 µs per 4 KiB page, against 1.3–2.4 µs for the kernel's own page faults. Each first touch goes through the `userfaultfd` handler, followed by a synchronous `MADV_COLLAPSE`. On the `phase` pattern, the total runtime is 1.3 s, against 0.19 s for `always`.
- *On random data it is slower than both baselines* (chase 287 ms vs 211 for `disabled` and 119 for `always`). In E1, there were 2,166 failed merges over 65 samples. E11 explains this: with random access, regions reach the density threshold only near the end of filling, so merges continue for about 0.6 s into the measured phase. Once they are done, `selective` is as fast as `always`. E13 shows the cause: all regions cross the threshold at the same moment, and one thread merges them one after the other.

*Remark.* The rule for deciding which regions to merge works. The way it is done, with a user-space fault handler and a synchronous merge, costs too much. E6 shows how much this matters for real programs.

=== Allocator churn

`allocation` (many small glibc `malloc`/`free` calls) is within 1% under every setting, and `AnonHugePages` stays at 0 even with `enabled=always`. glibc serves these small requests from heap areas that are never aligned to 2 MiB, so the kernel never gets a chance to use a huge page. Fleetbench, which uses TCMalloc, does gain 10% in E6, and E10 confirms that the allocator is the reason.

=== Reclaiming unused huge pages: `selective_reclaim` (E7)

The `phase` result showed that memory filled once and then left unused is never given back. E7 shows that this is really two different problems:

- *Cold data:* in `phase`, 512 MiB is written and then mostly unused. This is not specific to huge pages: with 4 KiB pages, the process also keeps 514.8 MiB. The only way to free it is to move the data to swap, because the data is still valid.
- *Zero-filled parts of a huge page:* with `partial`, half of each 2 MiB page is never used. This *is* a huge-page problem, because 4 KiB pages would never have allocated those parts. They can be released directly.

*How `selective_reclaim` works:*
- *Detecting accesses:* every 100 ms, a thread removes access to each merged 2 MiB region for one round (`PROT_NONE`). The first access raises a signal, whose handler records it and restores access. This works without root.
- *Releasing zero parts:* if at least 256 of a region's 4 KiB pages contain only zeros, they are released (`MADV_DONTNEED`), and the region is no longer merged.
- *Moving cold data out:* a region not accessed for 10 rounds (1 s) is paged out to swap (`MADV_PAGEOUT`).
- *Merging again:* a region that becomes busy again for the same number of rounds is merged back (`MADV_COLLAPSE`).
- *Correctness:* a test with 8 threads racing on the same memory ran more than 45 times under an aggressive setting, with 0 failures.

#figure(
  table(
    columns: 3,
    align: (left, center, center),
    table.header([*Workload*], [*RSS, `selective` → `selective_reclaim`*], [*Steady ns/op: `selective` → `selective_reclaim` (`disabled`)*]),
    [chase · phase],   [515 → 5.1 MiB], [8.9 → 9.9 (8.8)],
    [hash · phase],    [515 → 5.1 MiB], [23.6 → 25.9 (23.5)],
    [matrix · phase],  [515 → 5.1 MiB], [530 → 600 (526)],
    [chase · partial], [515 → 259 MiB], [86.9 → 99.8 (107.6)],
    [hash · partial],  [515 → 259 MiB], [52.7 → 58.5 (63.2)],
    [matrix · partial],[515 → 259 MiB], [609 → 611 (626)],
  ),
  caption: [E7, 512 MiB, with a temporary 4 GiB swap file, median of 5 runs, cold threshold of 3 rounds.],
)

#figure(image("thp_study/plots/E7_reclaim_main.png", width: 90%), caption: [E7: memory use and steady-state time with and without reclaim.])

#figure(
  table(
    columns: 3,
    align: center,
    table.header([*Cold threshold*], [*chase dense: pages moved out / ns/op*], [*chase phase RSS*]),
    [1 round (100 ms)],  [212 / 122.8], [5.1 MiB],
    [3 rounds (300 ms)], [166 / 112.8], [7.1 MiB],
    [10 rounds (1 s)],   [0 / 95.1 (`selective`: 92.0)], [5.1 MiB],
  ),
  caption: [E7: effect of the cold threshold.],
)

*Remarks.*
- *Memory use drops by 99% on `phase` and by 50% on `partial`,* for 1–16% more steady-state time on those patterns. On `partial`, memory use falls to exactly the 4 KiB level (259 against 258 MiB).
- *The cold threshold is the main trade-off.* With a short threshold, regions that are simply waiting while the rest of memory is filled look cold. They are moved to swap and merged again later, which costs 20–30% on dense data. At 1 s this almost disappears (within 3%). A better rule would be to stop ageing regions while memory is still being filled, so no long threshold is needed.
- *Moving cold data out needs swap.* Without swap, it only splits the huge page and frees nothing. Releasing zero parts needs no swap.
- *Detecting accesses from user space has a hidden cost.* While a region has no access rights, a system call that writes into it (for example `read()` from a file) fails instead of raising the signal. E6 hit this bug for real (see below). Detecting accesses in the kernel would avoid it; Linux's DAMON subsystem, which already tracks memory accesses for reclaim, would be a natural basis.
- *The rule for releasing zero parts was later changed* (E13c), because it undid promotions that the promotion rule would make again.

=== External benchmarks (E6)

The five benchmarks ran unmodified, with the same harness as the kernels, on the distribution kernel (Linux 6.8.0-149).

- *GUPS:* the vMitosis version, 8 GiB table, $2^(30)$ updates.
- *GAPBS:* BFS, PageRank (PR) and connected components (CC) on a saved Kronecker graph with $2^(25)$ vertices and 524 million edges, 8 threads.
- *Redis:* 4 million keys of 512 bytes, measured with `redis-benchmark` (GET, SET, LPUSH, LRANGE), then a background save (`BGSAVE`), which forks the server.
- *Fleetbench:* the default benchmarks of its 9 suites.
- *GraphBench:* a GraphSAGE model trained on the `bluesky_quotes` dataset and on 20,000 algorithmic-reasoning graphs.

The configurations covered clean and fragmented memory, every `enabled` and `defrag` mode, each mTHP size, and "opt-in": environment variables that make glibc, jemalloc and PyTorch request huge pages themselves. Our handler was applied to these programs through a library loaded before them (`LD_PRELOAD`), which turns every allocation of at least 4 MiB into a `selective` container.

#figure(
  text(size: 9pt, table(
    columns: 6,
    align: (left, center, center, center, center, center),
    table.header([*Configuration*], [*GUPS (rate)*], [*GAPBS BFS / CC / PR*], [*Redis SET rps / LPUSH p99 / fork*], [*Fleetbench*], [*GraphSAGE quotes / alg.*]),
    [clean, `always`],                  [*1.44*], [0.93 / 0.82 / *0.65*], [1.03 / *1.90* / *0.17*], [*0.90*], [*0.69* / 0.99],
    [clean, `madvise`, no opt-in],      [1.00],   [1.00 / 1.01 / 1.02],   [1.00 / 0.99 / 1.05],     [0.99],   [1.02 / 0.99],
    [clean, `madvise` + opt-in],        [1.49],   [0.93 / 0.80 / 0.68],   [1.04 / 1.75 / 0.16],     [0.99],   [0.66 / 0.96],
    [clean, mTHP 16 KiB–1 MiB],         [0.95–1.05], [≈0.97 / ≈0.98 / 0.97–1.16], [≈1],           [0.97–0.99], [0.79–0.94 / ≈1],
    [fragmented, `always`],             [1.01],   [1.03 / 0.81 / 0.62],   [1.03 / 1.07 / 1.22],     [0.91],   [*1.57* / 1.01],
    [fragmented, `madvise` + opt-in],   [1.30],   [0.92 / 0.79 / 0.65],   [1.04 / 1.83 / 0.19],     [1.01],   [0.68 / 0.95],
    [fragmented, `never`],              [0.90],   [1.02 / 1.01 / 1.18],   [1.03 / 0.46 / 1.24],     [1.02],   [1.01 / 1.09],
    [clean, `selective` (preload)],     [*1.62*], [3.18 / 1.60 / 0.72],   [1.00 / 2.63 / 0.18],     [0.93],   [8.4 / *29*],
    [clean, `selective_reclaim` (preload)], [1.12], [3.18 / 1.58 / 0.69], [0.99 / 2.39 / 0.21],     [0.95],   [10.0 / *36*],
  )),
  caption: [E6: median of 3 runs divided by clean memory with `never`. For times (GAPBS, p99, fork, Fleetbench, GraphSAGE) lower is better; for rates (GUPS, rps) higher is better.],
)

*Remarks.*
- *Huge pages help all five benchmarks on clean memory.* With `always`: GUPS +44%, PageRank −35%, GraphSAGE −31%, Fleetbench −10% (hash tables −23%), and Redis GET throughput +8%. The ranking matches the kernels: random access over a large memory area gains the most.
- *Redis shows both sides of the trade-off.*
  - The fork for the background save is 6× faster (37 → 6.2 ms), because there are 512× fewer page-table entries to copy. This goes against the usual advice that huge pages are bad for Redis.
  - But the LPUSH p99 latency almost doubles (0.80 → 1.52 ms). After the fork, the first write to a shared huge page copies all 2 MiB of it.
  - Redis's own default (turning huge pages off for itself) removes both the cost and the fork gain.
  - A policy for Redis would need to stop merging just before a fork and merge again after it, or at least treat the fork as a special event.
- *`madvise` without opt-in is the same as `never`.* None of the five programs asks for huge pages by itself. With opt-in, the glibc, jemalloc and PyTorch programs get the full gain. Fleetbench does not, because its TCMalloc is linked into the binary and ignores those variables.
- *On fragmented memory, asking for huge pages matters more than `enabled=always`.*
  - For regions that did not ask for huge pages, the kernel only tries compaction lightly, even with `defrag=always`.
  - `always` without opt-in obtained only 222–352 MiB of huge pages, and GUPS lost its whole gain (1.01).
  - GraphSAGE was even *57% slower than `never`*: it paid for compaction stalls and got almost no huge pages in return. This is the worst result in the study.
  - `madvise` with opt-in kept almost everything (GUPS 1.30, GraphSAGE 0.68).
  - So a targeted policy that only asks for huge pages where they pay off is better than a system-wide `always`.
- *Our handler gives the best GUPS (1.62×)* and is close to `always` on PageRank and Redis throughput. It merges all 4,096 regions of the GUPS table.
  On fragmented memory it still reaches 1.52×, far ahead of `always` (1.01), even though 947 of the 4,096 regions could not be merged. Asking for each region explicitly gets most of the huge pages that `always` misses.
- *But it is very expensive for programs that keep allocating large blocks.* Every new block of at least 4 MiB becomes a container whose first touches go through `userfaultfd`:
  - BFS is 3.2× slower and CC 1.6× slower: they allocate new arrays for every trial.
  - GraphSAGE creates 5,150 containers per run and becomes 8–36× slower.
  - Redis LPUSH p99 is 2.4–2.6× worse.
  - This is the filling cost seen on the kernels, multiplied by the number of allocations. Handling faults in user space is acceptable for a few long-lived regions, not for every allocation.
- *`selective_reclaim` loses most of the GUPS gain* (1.12 against 1.62). The access-detection faults of its reclaim thread are the likely cause, although they were not measured separately.
- *Running the handler inside unmodified programs revealed two bugs, now fixed.*
  - *Lost reads:* in 2 GAPBS runs, a file read into a region without access rights failed silently, and the graph was loaded with 0 edges.
  - *Endless loop:* the crash that followed turned into an endless loop of page faults, because a wrapper also intercepted the handler's own signal reset.
  - *Status:* both are fixed, and the affected runs were repeated with correct results. The kernel-only experiments could not have found these bugs, which shows the value of testing on real programs.

*TLB misses, page faults and memory (E6).* The runs also recorded hardware counters for the whole process (all threads, user space).

#figure(
  text(size: 9pt, table(
    columns: 5,
    align: (left, center, center, center, center),
    table.header([*Benchmark*], [*dTLB miss %: `never` / `always` / `selective`*], [*dTLB misses `always` / `selective`*], [*Page faults `always` / `selective`*], [*RSS MiB `never` → `selective`*]),
    [GUPS],       [33.3 / 29.1 / *25.9*], [0.88 / *0.78*], [n/a],              [8193 → 8195],
    [GAPBS],      [31.6 / 16.6 / *12.9*], [0.53 / *0.41*], [*0.012* / 0.99],   [4511 → 4512],
    [Redis],      [0.11 / 0.07 / 0.11],   [*0.70* / 1.10], [*0.039* / 0.58],   [3183 → 3188],
    [Fleetbench], [0.47 / *0.19* / 0.34], [*0.42* / 0.74], [*0.008* / 0.56],   [2589 → 2572],
    [GraphSAGE],  [0.16 / *0.05* / 0.22], [*0.35* / 1.58], [*0.048* / 1.31],   [7752 → *8055*],
  )),
  caption: [E6, clean memory, medians. Miss and fault counts are relative to `never`.],
)

- *Where huge pages cover long-lived data (GUPS, GAPBS), `selective` has the fewest TLB misses of all configurations.*
- *`selective` does not reduce the number of page faults* (0.6–1.3× of `never`), while `always` divides it by 20–125. Until a region reaches the density threshold, every 4 KiB first touch is a separate fault through the handler.
- *On Redis and GraphSAGE, TLB misses go up despite the huge pages.* The counters include the handler's own threads, and both programs create and free many containers. This is a hypothesis; the threads were not counted separately.
- *The handler's memory overhead is at most 0.1%,* except GraphSAGE (+300 MiB, +4%), because the containers of freed blocks are rounded up to 2 MiB.

=== Kernel 6.17 and the bpf_fault backend (E8)

The results above show that the handler's cost is the `userfaultfd` round trip on every first touch: the fault wakes a thread in user space, which resolves it and wakes the faulting thread again. bpf_fault (SOSP'26) lets a BPF program handle page faults inside the kernel, in the faulting thread. We ported `selective` to it:
- *In the kernel,* the BPF program counts touches per 2 MiB region and reports regions that reach the threshold through a ring buffer. The kernel installs an ordinary 4 KiB page; bpf_fault cannot install a 2 MiB page itself.
- *In user space,* the promotion thread is unchanged (`MADV_HUGEPAGE`, then `MADV_COLLAPSE`).
- *The decision rule is the same* (384 touched pages, of which 256 contiguous), so the two versions differ only in where the fault is handled.

bpf_fault is a patched Linux 6.17, so we first checked how much the kernel change alone moves the results (K617). On the C kernels, the steady state is 3–14% faster on 6.17, which is mostly within run-to-run noise, with one real exception: `hash` with `use_zero_page=1` now gets huge pages (see `use_zero_page` above). `matrix` `phase` first looked 3.5× slower, but the K73 run showed that this pattern gives one of two speeds (about 570 or about 2,030 ns/op) on every kernel and policy, even `disabled`; with few samples the median jumps between them. It is not a kernel effect. On the external benchmarks the baselines are 0–13% faster. On fragmented memory, `always` now obtains far more huge pages (GUPS 222 → 2,234 MiB). For these reasons, E8–E11 are compared only with each other.

Three problems found during the installation affect the results:
- *`MADV_COLLAPSE` returns `EAGAIN` on 6.17* while a region is still being written. Both handlers now wait 1 ms and retry, so `selective` in E8 differs slightly from E6.
- *Fleetbench deadlocked under bpf:* the BPF program was loaded inside TCMalloc while TCMalloc held a lock. The library now loads it at start-up.
- *No hardware counters in the first E8–E11 runs:* Ubuntu's `perf` refuses to run on a custom kernel. After fixing the harness, the clean-memory configurations of E8 were run again (75 runs, "E8perf") to get the TLB data below.

#figure(
  text(size: 9pt, table(
    columns: 6,
    align: (left, center, center, center, center, center),
    table.header([*Configuration*], [*GUPS (rate)*], [*GAPBS BFS / CC / PR*], [*Redis LPUSH p99 / fork*], [*Fleetbench*], [*GraphSAGE alg. / quotes*]),
    [clean, `always`],              [1.51],   [0.92 / 0.77 / 0.68],       [1.35 / 0.14], [*0.88*], [*1.00 / 0.63*],
    [clean, `madvise` + opt-in],    [*1.55*], [*0.91 / 0.76 / 0.64*],     [1.25 / 0.18], [0.99],   [0.98 / 0.64],
    [clean, `selective` (userfaultfd)], [1.51], [2.03 / 1.23 / 0.71],     [2.02 / 0.15], [0.93],   [18.3 / 5.2],
    [clean, `selective` (bpf)],     [1.46],   [*1.19 / 0.96* / 0.67],     [2.02 / 0.14], [0.94],   [*5.9 / 1.34*],
    [fragmented, `always`],         [1.08],   [0.92 / 0.75 / 0.67],       [1.99 / 0.89], [0.90],   [1.07 / 0.85],
    [fragmented, `madvise` + opt-in], [*1.49*], [0.90 / 0.74 / 0.67],     [1.89 / 0.23], [0.97],   [0.96 / 0.64],
    [fragmented, `selective` (userfaultfd)], [1.46], [2.05 / 1.19 / 0.71], [2.70 / 0.23], [0.94], [18.5 / 5.0],
    [fragmented, `selective` (bpf)], [1.27],  [1.20 / 0.90 / 0.68],       [2.50 / 0.27], [0.95],   [6.0 / 1.35],
  )),
  caption: [E8 (Linux 6.17): median of 3 runs divided by clean memory with `never` on the same kernel.],
)

*Remarks.*
- *Handling the fault in the kernel removes most of the handler's cost for programs that allocate often.* BFS goes from 2.03× to 1.19× and CC from 1.23× to 0.96× (now faster than `never`). GraphSAGE goes from 18× to 5.9× and from 5.2× to 1.34×. The remaining gap to `always` is the cost of creating a container per allocation, plus the 4 KiB first touches before a region is promoted.
- *Coverage is the same where data lives long* (GUPS, GAPBS, Fleetbench). On GraphSAGE the bpf version promotes fewer regions (21,000 against 47,000; 4.2 against 7.6 GiB): first touches are now so fast that many short-lived blocks are freed before their promotion is processed.
- *On fragmented memory the bpf version loses more huge pages* (GUPS 6.2 against 7.7 GiB, 988 against 254 failed regions). Faults now arrive faster than the promotion thread can compact memory. This is a hypothesis: the queue length was not recorded.
- *Neither version beats `madvise` with opt-in,* which matches or beats them everywhere at no cost. The handler is only worth its cost where the application cannot or does not ask for huge pages itself, and where sparse data must be avoided.

*TLB misses and page faults (E8perf).* Same counters as in E6, summed over the benchmark's processes, median of 3 runs, clean memory, Linux 6.17.

#figure(
  text(size: 9pt, table(
    columns: 6,
    align: (left, center, center, center, center, center),
    table.header([*Benchmark*], [*`never`*], [*`always`*], [*`madvise` + opt-in*], [*`selective` (userfaultfd)*], [*`selective` (bpf)*]),
    table.cell(colspan: 6, align: left)[_dTLB miss rate (%), then misses relative to `never`_],
    [GUPS],       [32.5], [21.7 · 0.66],        [22.2 · 0.68],        [22.4 · 0.68],        [*20.8* · 0.69],
    [Redis],      [0.091],[0.047 · 0.50],       [*0.046 · 0.50*],     [0.111 · *1.29*],     [0.056 · 0.64],
    [Fleetbench], [0.44], [*0.11 · 0.23*],      [0.44 · 1.01],        [0.31 · 0.71],        [0.28 · 0.64],
    [GraphSAGE],  [0.14], [*0.045 · 0.28*],     [0.056 · 0.35],       [0.70 · *8.5*],       [0.15 · 1.30],
    table.cell(colspan: 6, align: left)[_page faults relative to `never`_],
    [GAPBS],      [1], [0.006], [*0.004*], [1.00], [0.96],
    [Redis],      [1], [*0.035*], [0.047], [0.75], [0.54],
    [Fleetbench], [1], [*0.008*], [1.00], [0.56], [0.60],
    [GraphSAGE],  [1], [0.048], [*0.029*], [1.30], [1.30],
  )),
  caption: [E8perf (Linux 6.17, clean memory). GAPBS's miss rate is too unstable to report (see below). GUPS's page faults are not counted: its table is filled before `perf` attaches. Fleetbench's TCMalloc ignores the opt-in variables, so its opt-in column equals `never`.],
)

*Remarks.*
- *Both versions of the handler give the same TLB reduction as `always` where data lives long.* On GUPS, every configuration with huge pages has 31–34% fewer misses. GUPS still misses on 21–22% of its accesses even with huge pages: its 8 GiB table is larger than what the second-level TLB can map with 2 MiB pages (1,536 entries, 3 GiB).
- *The extra TLB misses of E6 come from the user-space handler.* On Redis, the `userfaultfd` version has 29% *more* misses than `never`, while the bpf version has 36% fewer. On GraphSAGE the `userfaultfd` version has 8.5× more misses and 65% more memory accesses, against 1.30× and 23% for bpf. This confirms the hypothesis of E6: the counters include the handler's own threads, and their work disappears when the fault is handled in the kernel.
- *Neither handler reduces the number of page faults* (0.54–1.30× of `never`), while `always` divides it by 20–170. bpf_fault still installs 4 KiB pages until a region is promoted, so every first touch before the threshold remains a fault. Only the cost of each fault drops.
- *GAPBS is left out of the miss rates:* between repetitions of the same configuration, its miss rate varies from 0.04% to 13% on 6.17 and 7.3, while its run times stay stable. Investigated on 7.3, the extra misses are 4 KiB page walks, even though 4,500 of GAPBS's 4,507 MiB are in 2 MiB pages and its mappings are identical in every run. The most likely cause is the virtual machine: the TLB caches the combined guest-to-host translation, which is only as large as the smaller of the two pages. Where the hypervisor backs the guest's memory with 4 KiB pages, a 2 MiB page in the guest still uses 4 KiB TLB entries. This cannot be checked from inside the guest. These extra walks make a run only about 1% slower.
- *Caveat:* on 6.17 the events were recorded without the user-space-only modifier that E6 used, so these counts probably also include kernel-mode accesses. Compare them only with each other, not with E6. The re-run also gives new timings: `always`, opt-in and bpf agree with E8 within about 10%, but the `userfaultfd` version was slower this time (BFS 3.09× instead of 2.03×, GraphSAGE 32× instead of 18×), which shows how variable its cost is.

=== The handler without its policy (E9)

E9 repeats E8's handler runs with both thresholds set to 1 page, so every region is merged on its first fault. This separates the cost of the density rule from the cost of the mechanism.

#figure(
  text(size: 9pt, table(
    columns: 6,
    align: (left, center, center, center, center, center),
    table.header([*Configuration*], [*GAPBS BFS / CC / PR*], [*Redis LPUSH p99 / fork*], [*GraphSAGE alg. / quotes*], [*Huge MiB GAPBS / Redis*], [*GAPBS regions promoted / failed*]),
    [`selective` (userfaultfd), rule],    [2.03 / 1.23 / 0.71],       [2.02 / 0.15],     [18.3 / 5.2],     [4506 / 3128],     [8,224 / 6],
    [`selective` (userfaultfd), no rule], [*1.22 / 0.95* / 0.68],     [*1.09* / 0.82],   [*10.0 / 2.6*],   [*3566 / 612*],    [4,037 / *4,208*],
    [`selective` (bpf), rule],            [1.19 / 0.96 / 0.67],       [2.02 / 0.14],     [5.9 / 1.34],     [4506 / 3120],     [8,224 / 0],
    [`selective` (bpf), no rule],         [1.21 / 0.96 / 0.69],       [1.85 / 0.18],     [5.9 / 1.35],     [4510 / 3136],     [8,243 / 1],
  )),
  caption: [E9 (Linux 6.17, clean memory): relative to `never`. "No rule": both thresholds set to 1 page.],
)

*Remarks.*
- *With `userfaultfd`, the rule's cost is the 384 faults it waits for.* Each first touch before the threshold is a round trip to user space. With a threshold of 1 page, BFS falls from 2.03× to 1.22× and GraphSAGE from 18× to 10×, about the same gain as moving to bpf.
- *But merging on the first fault often fails.* Other threads are still writing the region, so `MADV_COLLAPSE` keeps returning `EAGAIN` and the handler gives up. For GAPBS, 4,208 of 8,245 regions failed; for Redis, 1,453 of 1,599, leaving 612 MiB of huge pages instead of 3.1 GiB. Fewer huge pages also explain Redis's better LPUSH p99 and slower fork: less copying of whole 2 MiB pages after the fork.
- *With bpf, the threshold barely matters* (within ±5%), because faults are cheap and the promotion thread is the bottleneck either way.
- *The rule's real value is sparse data,* and these five benchmarks have almost none, so here the rule can only cost. On `pop_bench`'s sparse pattern, the rule promotes 0 of 32 regions, and merging every region promotes all 32.

=== Allocator: glibc vs TCMalloc (E10)

TCMalloc was built as a shared library from Fleetbench's own copy and loaded with `LD_PRELOAD`.

#figure(
  text(size: 9pt, table(
    columns: 7,
    align: (left, left, center, center, center, center, center),
    table.header([*Working set*], [*Allocator*], [*Fill ms*], [*Total ms*], [*Huge MiB*], [*Minor faults*], [*dTLB load miss %*]),
    [512 MiB], [glibc],    [140 → 138],     [266 → 262],      [0 → *0*],    [69k → 69k],     [0.63 → 0.63],
    [512 MiB], [TCMalloc], [147 → *83*],    [291 → *223*],    [0 → *270*],  [67k → *445*],   [0.40 → *0.13*],
    [2 GiB],   [glibc],    [547 → 548],     [1252 → 1252],    [0 → 6],      [274k → 272k],   [0.64 → 0.64],
    [2 GiB],   [TCMalloc], [585 → *367*],   [1258 → *1017*],  [0 → *1052*], [266k → *1.6k*], [0.40 → *0.15*],
  )),
  caption: [E10, `allocation` kernel (objects up to 8 KiB): `disabled` → `always`, medians.],
)

- *glibc never gets huge pages from many small allocations, not even with `always`:* its heap is not aligned to 2 MiB and grows in small steps. TCMalloc allocates in 2 MiB-aligned spans, so `always` gives it full coverage: filling is 37–43% faster, total time 19–23% faster, with 150× fewer page faults and 3× fewer TLB misses.
- *Even without huge pages, TCMalloc has a third fewer TLB misses than glibc* (0.40 against 0.63%).
- *For GUPS and GAPBS, which allocate large arrays, the gain from `always` is the same with both allocators* (BFS / CC / PR 0.91 / 0.74 / 0.65 with glibc, 0.88 / 0.72 / 0.65 with TCMalloc). This TCMalloc build does not ask for huge pages by itself: `madvise` is the same as `never`.
- *TCMalloc removes the handler's penalty on BFS and CC* (2.00 → 0.91 and 1.19 → 0.93). With glibc, every trial's arrays are a new `mmap`, so a new container. TCMalloc reuses four reserved ranges of 1 GiB, which the handler adopts once and which stay filled, so later trials take no faults through the handler.
- *PageRank gets slower with TCMalloc and `selective`* (1.21×, with 4.0 of 4.5 GiB in huge pages). This is unexplained. A possible cause is TCMalloc returning freed spans to the kernel inside the adopted ranges, which the handler then sees as new first touches.

=== Threads (E11)

`pop_bench` fills 1 GiB with 1–8 threads, then runs a 1 s steady phase. It now also records how much memory is already huge when filling ends, and how long promotion continues afterwards.

#figure(
  text(size: 9pt, table(
    columns: 6,
    align: (left, left, center, center, center, center),
    table.header([*Pattern*], [*Mode*], [*Fill µs/page, 1 / 2 / 4 / 8 threads*], [*Speed-up at 8 threads*], [*Huge MiB at end of fill / settle ms (1 thread)*], [*Steady ns/op*]),
    [dense],  [4 KiB],      [2.06 / 1.11 / 0.58 / 0.30], [6.8×],   [0 / 0],          [44.9],
    [dense],  [`always`],   [1.71 / 0.55 / 0.27 / 0.15], [11×],    [1024 / 0],       [35.8],
    [dense],  [`selective`],[6.58 / 7.99 / 5.00 / 4.19], [*1.6×*], [1024 / 0],       [35.7],
    [dense],  [bpf],        [4.11 / 1.69 / 0.87 / 0.42], [9.8×],   [840 / 159],      [36.2],
    [random], [`always`],   [1.09 / 0.55 / 0.28 / 0.16], [7.0×],   [1024 / 0],       [35.5],
    [random], [`selective`],[7.35 / 8.84 / 5.69 / 4.73], [1.6×],   [*354 / 559*],    [35.6],
    [random], [bpf],        [2.76 / 1.52 / 0.78 / 0.43], [6.4×],   [274 / 627],      [36.3],
    [sparse], [4 KiB],      [2.51 / 1.18 / 0.71 / 0.66], [],       [0 / 0],          [13.3],
    [sparse], [`always`],   [*141.6* / 83.2 / 43.9 / 23.3], [],    [1024 / 0],       [*27.4*],
    [sparse], [`selective`],[9.42 / 9.20 / 7.04 / 6.02], [],       [0 / 0],          [14.1],
    [sparse], [bpf],        [2.78 / 1.74 / 1.09 / 0.68], [],       [0 / 0],          [13.8],
  )),
  caption: [E11, `pop_bench` (Linux 6.17), 1 GiB, medians of 3 runs. "Settle": time after filling until the amount of huge pages stops growing.],
)

#figure(
  table(
    columns: 4,
    align: (center, center, center, center),
    table.header([*Threads*], [*BFS `always` / `selective`*], [*CC `always` / `selective`*], [*PR `always` / `selective`*]),
    [1], [0.92 / 1.10],     [0.69 / 0.76],     [0.68 / 0.67],
    [2], [0.92 / 1.37],     [0.70 / 0.87],     [0.66 / 0.67],
    [4], [0.92 / 1.59],     [0.70 / 0.97],     [0.67 / 0.71],
    [8], [0.90 / *1.99*],   [0.71 / *1.19*],   [0.65 / 0.71],
  ),
  caption: [E11, GAPBS: time relative to `never` with the same number of threads.],
)

*Remarks.*
- *The `userfaultfd` handler does not scale with threads.* Filling gets only 1.6× faster from 1 to 8 threads, against 7–11× for the kernel, because one handler thread serves every fault. The bpf version scales like the kernel (9.8×), since each thread handles its own fault.
- *With bpf, the promotion thread becomes the bottleneck.* At 8 threads only 96 of 1,024 MiB is huge when filling ends, and promotion continues for 674 ms. Once it is done, the steady state is the same as `always`.
- *This explains `selective`'s poor result on random data in E1.* With random access, only 354 of 1,024 MiB is huge when filling ends; the rest takes another 0.6 s. E1's measurement starts right away, so it measures half-promoted memory. After promotion has finished, `selective` on random data equals `always` (35.6 against 35.5 ns/op).
- *Sparse data:* both handlers correctly promote nothing and run as fast as 4 KiB pages. `always` costs 56× more per touched page while filling (it zeroes 2 MiB per touch) and is 2× *slower* afterwards (27.4 against 13.3 ns/op).
- *On GAPBS, `always` gives the same gain at every thread count.* `selective` adds a roughly constant 0.2 s per BFS trial, the serialised handler work for the new arrays. Since it does not shrink with more threads, it grows from +10% at 1 thread to 2× at 8. The single-threaded kernels of E1–E7 therefore show the handler in its best light.

=== Is the goal met? Within 5% of `always`, with fewer huge pages

The project's goal is a policy that performs within 5% of `always` while using fewer huge pages. We checked it on E1 (Linux 6.8), comparing `selective` with `always`.

#figure(
  table(
    columns: 5,
    align: (left, center, center, center, left),
    table.header([*E1, 512 MiB*], [*Steady state `selective` / `always`*], [*Total time `selective` / `always`*], [*Huge pages saved*], [*Verdict*]),
    [sparse (chase / hash / matrix)], [0.42 / 0.54 / 0.86], [0.09–0.13], [*100%*], [*goal met*],
    [dense (chase / hash / matrix)],  [0.99 / 1.01 / 0.99], [2.1–4.7],   [0%],     [same as `always`],
    [`matrix` phase],                 [1.01],               [6.3],       [0%],     [same as `always`],
    [chase / hash phase],             [1.11 / 1.20],        [4.7–6.9],   [0%],     [missed],
    [random (chase / hash / matrix)], [2.41 / 2.60 / 1.21], [2.5–7.0],   [0%],     [missed],
  ),
  caption: [Goal check on E1. Below 1 means `selective` is faster.],
)

- *The goal is met where it matters most, on sparse data.* `selective` uses no huge pages and is *faster* than `always`, which wastes 2 MiB per touched page (6 against 514 MiB of memory).
- *On dense data, it matches `always` in the steady state,* but saves nothing, since every region is eventually dense.
- *It never saves huge pages on dense, random or `phase` data.* `phase` only becomes sparse after filling, which is the job of `selective_reclaim` (E7).
- *Including the filling cost, it is within 5% only on sparse data (3 of 12 cases).* Each merge costs about 1.1–1.3 ms per dense region and 2.5–6.4 ms per random region, on top of 4 KiB faults through the handler.
- *The misses on random data come from the measurement window, not from lost huge pages* (E11). If the measurement started after promotion has finished, they would match `always`. E13 measured both cases and confirms it: once promotion has finished, random data gets 1.34× over 4 KiB pages, against 1.38× for `always`.

=== The newest kernel: Linux 7.3 (K73)

Six releases separate 6.17 from the current stable kernel (7.3.8). Several of them change THP: a permanent huge zero page (6.18), changes to how `khugepaged` scans (7.1), `khugepaged` merging into mTHP sizes (7.2, tested in E12), and a new `userfaultfd` mode (7.3). No hook for handling page faults in BPF has been merged, so the bpf version of our handler cannot run on 7.3. We repeated E1, E3, E4 and the clean-memory external benchmarks with the `userfaultfd` handler.

#figure(
  table(
    columns: 6,
    align: (left, center, center, center, center, center),
    table.header([*Configuration*], [*Fleetbench*], [*GAPBS*], [*GraphSAGE*], [*GUPS*], [*Redis*]),
    [`never`],                    [1.00], [1.00], [0.99], [1.04], [1.04],
    [`always`],                   [0.99], [1.00], [1.00], [0.95], [1.04],
    [`madvise` + opt-in],         [1.02], [0.99], [1.00], [1.00], [0.97],
    [`selective` (userfaultfd)],  [0.99], [0.99], [1.05], [1.03], [1.05],
  ),
  caption: [Performance on 7.3 relative to 6.17 (above 1: 7.3 is better), geometric mean over each benchmark's metrics, 3 runs each.],
)

- *Nothing that matters changed between 6.17 and 7.3.* Every external benchmark is within ±5%, which is the noise level with 3 runs. The amount of huge pages is identical, and so are the handler's counters (BFS 3.13× of `never` on 7.3 against 3.09× on 6.17). TLB misses and page faults are the same within 2%.
- *On the C kernels,* the steady state is within run-to-run noise. Filling memory is 3–10% faster on 7.3 with huge pages or mTHP, slightly more than the noise.
- *`khugepaged` (E3) behaves identically:* the same coverage, and 23,070 merges against 23,065.
- *The large kernel changes all happened between 6.8 and 6.17,* and 7.3 keeps them: faster baselines (GUPS 15–22%, Redis 3–14%, GAPBS 4–10% faster than on 6.8, `never` included), and the new `use_zero_page` behaviour.
- *For our handler, nothing in 6.18–7.3 replaces it:* the kernel still has no fault hook and no density-based promotion. 7.3's new `userfaultfd` mode could replace the way `selective_reclaim` detects accesses (removing access rights, E7), but we did not try it.

=== `khugepaged` merging into mTHP sizes (E12)

Since Linux 7.2, `khugepaged` can merge small pages into mTHP sizes. This is the kernel's closest built-in answer to our sparse case: merge a partly used region at a smaller size, so that the unused parts are not filled. E12 uses E3's fast settings (scan every 100 ms, 3 s wait), enables exactly one mTHP size, and compares with 2 MiB only and with 64 KiB plus 2 MiB.

#figure(
  text(size: 9pt, table(
    columns: 6,
    align: (left, center, center, center, center, center),
    table.header([*Sizes enabled for `khugepaged`*], [*Memory, `sparse` (MiB)*], [*Memory, `partial` (MiB)*], [*`matrix` dense (ns/op)*], [*`chase` dense (ns/op)*], [*`chase` sparse (ns/op)*]),
    [none (4 KiB)],                [5],     [258], [604–621], [110–114], [46–59],
    [16 KiB],                      [17],    [258], [709],     [122],     [50],
    [64 KiB],                      [65],    [258], [716],     [114],     [107],
    [64 KiB, `max_ptes_none=0`],   [*5*],   [258], [715],     [113],     [40],
    [256 KiB],                     [257],   [258], [637],     [129],     [107],
    [1 MiB],                       [513],   [258], [622],     [108],     [135],
    [2 MiB only],                  [513],   [514], [607],     [98],      [100],
    [64 KiB + 2 MiB],              [513],   [514], [608],     [93],      [98],
  )),
  caption: [E12 (Linux 7.3.8, 512 MiB): medians. Memory is measured after the 3 s wait; `partial` uses the first half of every region.],
)

*Remarks.*
- *Merging into mTHP sizes works and limits the waste.* `khugepaged` only fills the blocks that were touched, so memory on sparse data grows with the size (5 → 17 → 65 → 257 → 513 MiB), and half-used regions are not inflated at all below 2 MiB, while 2 MiB doubles them. With `max_ptes_none=0` only fully used blocks are merged, so nothing is wasted.
- *It brings no speed-up on this CPU.* An Intel TLB still needs one entry per 4 KiB page inside an mTHP, as E4 showed. Only 2 MiB makes `chase` faster (110 → 98 ns/op).
- *`khugepaged` keeps re-merging mTHP pages it already made.* On a fully merged 512 MiB region with 64 KiB pages, the number of pages stays at 8,192, but `khugepaged` attempts about 22,000 merges per second for as long as the region exists, using about 44% of a CPU. With 2 MiB it merges 256 pages once and stops. In the 7.3.8 source (`mm/khugepaged.c`), the scan treats a range already mapped by 64 KiB pages as a candidate again, and each attempt first allocates a new page, locks the address space for writing and flushes the TLB for the 2 MiB range, before noticing there is nothing to do. This fits the 17% slowdown of dense `matrix` at 16–64 KiB, although we did not measure the TLB flushes directly. With the default scan settings, attempts would be about 1,600× rarer, but they would never stop. We found related discussions upstream, but no report of this exact cost; a standalone write-up with a reproducer is in `thp_study/MTHP_KHUGEPAGED_RETRY.md`.
- *If 2 MiB is also enabled, it wins:* `khugepaged` tries the largest size first, so "64 KiB + 2 MiB" behaves like 2 MiB only, waste included. Using mTHP merging to limit waste means giving up 2 MiB for that memory area.
- *For our policy:* on sparse data mTHP merging uses far less memory than 2 MiB (65 against 513 MiB) without any handler, but on this CPU it gives no TLB benefit and costs CPU time. Our density rule (2 MiB only where at least 75% of the region is used) remains the better trade-off here. On CPUs that can map contiguous small pages with one TLB entry (AMD, ARM), mixing both could pay off: mTHP for partly used regions, 2 MiB for dense ones.

=== Promotion thresholds (E13)

Our handler promotes a 2 MiB region when either of two thresholds is reached: a number of touched pages (_density_) or a run of contiguous touched pages (_run_). Until now, only 384/256 (the default) and 1/1 (E9) were measured. E13 tries every pair from 64 to 512, on `chase` and `matrix` with 64 regions (128 MiB), 5 repetitions. It adds patterns that use only part of each region: `contiguous` (the first _p_ pages) and `scattered` (_p_ evenly spaced pages), for _p_ = 64 to 384. Each case is measured twice: right after filling, while promotions may still be running ("overlap"), and after the promotion queue is empty ("settled").

#figure(
  image("thp_study/plots/E13_threshold_tradeoff_chase.png", width: 95%),
  caption: [E13, `chase`: speed-up over 4 KiB pages against memory used, for every threshold pair.],
)

#figure(
  text(size: 9pt, table(
    columns: 6,
    align: (left, center, center, center, center, center),
    table.header([*`chase` pattern*], [*`always`*], [*`khugepaged`*], [*384/256 (old default)*], [*256/64*], [*Memory (MiB): 4 KiB / 384/256 / 256/64 / `always`*]),
    [dense],               [1.36 / 1.30],    [1.26], [1.31 / 1.22],     [1.36 / 1.24],     [128 / 128 / 128 / 128],
    [random],              [1.44 / 1.38],    [1.35], [*0.63* / 1.34],   [*0.82* / 1.34],   [128 / 128 / 128 / 128],
    [contiguous, 64 pages],[1.45 / 1.45],    [1.52], [0.94 / 0.94],     [1.25 / 1.37],     [16 / 16 / 128 / 128],
    [contiguous, 256],     [1.28 / 1.35],    [1.21], [1.24 / 1.29],     [1.32 / 1.36],     [64 / 128 / 128 / 128],
    [scattered, 64],       [*0.50* / 0.50],  [0.53], [0.95 / 0.97],     [0.98 / 0.95],     [16 / 16 / 16 / 128],
    [scattered, 128],      [*0.66* / 0.64],  [0.65], [1.00 / 0.95],     [1.00 / 0.99],     [32 / 32 / 32 / 128],
    [scattered, 384],      [1.36 / 1.37],    [1.30], [1.31 / 1.32],     [1.31 / 1.34],     [96 / 128 / 128 / 128],
    [sparse (4 pages)],    [*0.41* / 0.42],  [0.68], [0.96 / 0.93],     [0.86 / 0.90],     [1 / 1 / 1 / 128],
    [*geometric mean, 24 cases*], [1.04], [1.09 (12 cases)], [1.06], [*1.15*], [total 1,602 / 1,858 / 2,402 / 3,072],
  )),
  caption: [E13, `chase`: steady-state speed-up over 4 KiB pages, "overlap / settled". `khugepaged` (fast scanning, 3 s wait) was measured once.],
)

*Remarks.*
- *The old default 384/256 is too cautious.* It misses regions whose first 64–128 pages are used, where a huge page still pays off (1.45× with `always`). Density 256 with run 64 catches them through the run threshold, and still leaves the scattered and sparse regions alone. It is the best pair of the sweep: 1.15× on average, against 1.06× for the old default and 1.04× for `always`, with 22% less memory than `always`. Promoting on the first touch (1/1) is the worst (0.85×). *256/64 is now the handler's default.*
- *Our handler wins where `always` and `khugepaged` lose:* on sparse and scattered data, both kernel policies turn every touched region into a huge page and `chase` becomes *2× slower*. We think this comes from the cache, not the TLB: the test touches each page at offset 0, so inside a 2 MiB page the touched lines share their low address bits and compete for the same few cache sets. With 4 KiB pages they land on random physical frames. This is not verified, but it fits: `contiguous` data, with the same density but adjacent pages, gains 1.45× under `always`. It probably also explains the sparse `chase` slowdown in E1 and E4.
- *`matrix` is insensitive to every policy* (within ±5%). On it, our handler only saves memory.
- *The loss on random data is a burst of promotions, not a bad decision.* With random filling, all 64 regions cross the threshold within a few percent of the filling time. They are queued at once, and one thread merges them one after the other, about 2 ms each. When the measurement starts, 30–43 of the 64 regions are still waiting, and the merging runs on the same CPU as the program. Once the queue is empty, random data gets the full 1.34×. From the medians, the burst costs about 15 ms and then saves 32 ns per access, so it pays back after about 0.5 million accesses. A long-running program would not notice it.
- *Filling memory is still 4–5× slower than with `always`* (212 against 44 ms), because every first touch still goes through `userfaultfd`.

=== Promotion bursts and failed merges (E13b, E13c)

E13b tested two options in the handler, both off by default:
- *Early promotion:* the handler watches whether consecutive first touches jump between regions. If they do (an "interleaved" fill, as in `random`), it lowers the density threshold to 50% while the fill stays interleaved.
- *A separate CPU for the promotion thread,* so that merging no longer takes time from the program.

E13c then added a fix to the handler: a merge that fails with `EAGAIN` goes back on the queue, up to 8 times, waiting 1 to 64 ms between tries.

#figure(
  text(size: 9pt, table(
    columns: 6,
    align: (left, center, center, center, center, center),
    table.header([*`chase`, overlap (settled)*], [*`always`*], [*256/64*], [*+ early 50%*], [*+ own CPU*], [*+ both*]),
    [random],                    [1.44], [0.83 (1.40)], [0.93 (1.39)],                         [1.24 (1.40)],                    [*1.31* (1.40)],
    [random, scattered 384],     [1.39], [0.64 (1.37)], [0.75 (1.37)],                         [1.01 (1.38)],                    [1.17 (1.37)],
    [random, scattered 128],     [0.70], [*1.03* (1.01)], [*0.43* (0.68), memory 32 → 128 MiB], [0.97 (1.01)],                  [0.48 (0.70)],
    [dense],                     [1.35], [1.33 (1.32)], [1.34 (1.32)],                         [*1.05* (1.07), 58 of 64 fail],   [1.05 (1.07)],
    [contiguous 384],            [1.39], [1.30 (1.33)], [1.31 (1.32)],                         [*1.05* (1.06)],                  [1.11 (1.12)],
    [*geometric mean, 30 cases*],[1.03], [*1.12*],      [1.09],                                [1.11],                           [1.08],
  )),
  caption: [E13b (Linux 6.8): speed-up over 4 KiB pages, without the requeue fix. "Random, scattered" fills a scattered layout in random order: the fill is interleaved but never becomes dense.],
)

#figure(
  image("thp_study/plots/E13c_requeue_chase.png", width: 100%),
  caption: [E13c, `chase` (256/64, settled): huge-page coverage and speed-up with the promotion thread on the program's CPU, on its own CPU, and on its own CPU with requeue.],
)

*Remarks.*
- *Early promotion helps random data, but cannot tell a fill that will become dense from one that will stay sparse.* On random data it shortens filling (214 → 162 ms) and brings the steady state from 0.83 to 0.93. But on "random, scattered 128" every region reaches 50% of the threshold and is promoted: memory grows 4× and `chase` runs at 0.43×, exactly the waste the policy is meant to avoid. It is not worth enabling as it is.
- *Most of the loss during the burst is CPU sharing.* The test pins each program to one CPU, so merging takes time directly from it. With the promotion thread on another CPU, random data goes from 0.83 to 1.24, close to `always` (1.44).
- *But on another CPU, merges fail on data that is filled in order.* `MADV_COLLAPSE` now runs while the program is still writing, returns `EAGAIN`, and after 3 retries the region stays in 4 KiB pages: 58 of 64 dense regions failed (1.33 → 1.05). On one CPU this could not happen, because the program is stopped while the merge runs. It matters for every real multi-threaded or unpinned program (E11).
- *Requeueing fixes it.* With the promotion thread on its own CPU and no requeue, 295 regions failed across the `chase` cases, and dense data kept only 23% of huge pages (1.07×). With requeue no region fails, coverage is back to 100%, and dense data gets 1.26×. On the program's own CPU, merges never return `EAGAIN`, so requeue changes nothing there (the geometric means, 1.09 with requeue and 1.13 without, differ mainly because of one noisy case).
- *Own CPU plus requeue is the best combination:* 1.17× on average over the 30 `chase` cases, against 1.03× for `always`, and 1.23× on random data while promotions are still running (0.83× on one CPU). Dense and contiguous data stay 2–5% below the one-CPU runs, because the promotion thread now competes with filling. `matrix` is within ±1% in every variant.

*A new rule for giving memory back (E13c).* In E7, `selective_reclaim` released the zero parts of a region as soon as 256 of its subpages were zero. This undid promotions that the promotion rule would make again: half-used regions were promoted, then shrunk. The new rule only shrinks a region that would no longer be promoted (fewer non-zero subpages than the density threshold and no run as long as the run threshold).

#figure(
  image("thp_study/plots/E13c_reclaim_rule_chase.png", width: 95%),
  caption: [E13c, `chase`: memory and steady state of `selective_reclaim` with the old rule (E7) and the new rule.],
)

- *The new rule is consistent with promotion:* half-used regions are no longer shrunk (0–1 instead of 256) and keep their huge pages. Cold regions in `phase` are still moved out (512 → 2 MiB); that path is unchanged.
- *But keeping the huge pages does not make `selective_reclaim` faster.* On half-used data, `chase` runs at 92–100 ns/op, against 87 for plain `selective`; on dense data 99–112 against 91. The likely cause is the access detection, which removes the access rights of every promoted region in each period, not the shrinking. It was already visible in E7. Under the old rule, a shrunk region was no longer watched, which is why the old rule looked free on half-used data. Why reclaim costs less with 256/64 than with 384/256 is unexplained.
- *For half-used data, the old rule was the better deal:* half the memory at no extra cost. The way forward is cheaper access detection: watching only a fraction of the regions in each period, or reading the hardware's accessed bits (idle page tracking) instead of removing access rights.

=== Takeaways for our policy

+ *Target huge pages; do not enable them everywhere.* On fragmented memory, asking for huge pages per region (`MADV_HUGEPAGE` with `defrag=madvise`) kept the gains, while system-wide `always` lost them and could even be 57% slower than `never`.
+ *Create huge pages based on density.* The rule "touched pages ≥ 50% of the region" (`max_ptes_none` ≤ 256) kept all the gains on dense data and avoided all the memory waste on sparse data. The best thresholds for our handler are 256 touched pages or a contiguous run of 64 (E13): 1.15× over 4 KiB pages on average, against 1.04× for `always`, with 22% less memory.
+ *Spread the promotion work, and retry failed merges.* When every region becomes dense at once, a single promotion thread on the program's CPU is the bottleneck. A promotion thread on its own CPU, with failed merges retried later, gives 1.17× on average (E13c).
+ *Act early, but not in user space.* By default, `khugepaged` reacts in about 10 s, which is too late for short processes. Handling faults in user space is too slow for programs that allocate often (up to 36× slower) and does not scale with threads (E11). Moving the fault handling into the kernel with bpf_fault removed most of that cost (BFS 2.03× → 1.19×, E8). The next bottleneck is the promotion thread, which should be parallel or in the kernel too.
+ *Handle random access separately.* Merges failed most often there, and fragmentation made it worse.
+ *Give back unused memory.* Releasing zero parts of huge pages works without swap and brings memory use back to the 4 KiB level. Moving cold data out needs swap and a threshold of about 1 s. Accesses should be detected in the kernel (for example with DAMON), not by removing access rights from user space.
+ *Treat `fork()` specially.* Huge pages make the fork 6× faster, but double the tail latency of writes just after it.
+ *Take the allocator into account.* glibc's small allocations never get huge pages, while TCMalloc's 2 MiB-aligned spans do (E10). An allocator that reuses its memory also avoids paying the handler's cost again for every new array.
+ *Keep the density rule for sparse data, but make it cheap.* The rule only pays off on sparse data, where it saves 100% of the huge pages and is faster than `always`. Elsewhere it costs one slow fault per page until the threshold (E9), so the counting must happen in the kernel.
+ *Keep 2 MiB as the main size on x86.* Smaller mTHP sizes mainly reduce page-fault cost, and can even slow some programs down. `khugepaged` merging into mTHP sizes (Linux 7.2+) limits memory waste, but gives no TLB benefit on Intel and wastes CPU re-merging pages (E12).
+ *Our conclusions hold on the current kernel.* Linux 7.3 gives the same results as 6.17 (K73); the only THP behaviour that changed is `use_zero_page`, between 6.8 and 6.17.

=== Next steps

- Measure the access-detection cost of `selective_reclaim` separately (GUPS 1.62 → 1.12).
- Re-run E9–E11 with the fixed `perf` and the user-space-only modifier, to get TLB counters comparable with E6.
- Check the new 256/64 thresholds and the requeue fix on the external benchmarks: E13 only used two test programs on 128 MiB. Its `chase` touches every page at offset 0, which may exaggerate the cache penalty of huge pages on sparse data.
- Make access detection in `selective_reclaim` cheaper (watch a fraction of the regions, or use idle page tracking).
- Report the `khugepaged` mTHP re-merging cost upstream.
- Try 7.3's new `userfaultfd` mode for detecting accesses in `selective_reclaim`.
- Repeat the TLB measurements on real hardware, without a hypervisor.
- Make the E1/E2 driver wait until promotion has finished before measuring the steady state.
- Find out why PageRank slows down with TCMalloc and `selective` (E10).
- Test a fork-aware rule on Redis, and look at `max_ptes_shared`, which none of the experiments exercised.
- Repeat E4, E6 and E12 on ARM (Graviton) or AMD, to see whether mapping contiguous pages with one TLB entry changes the mTHP result.
- Repeat E5 with background compaction on, and with fragmentation that cannot be fully undone, to be closer to a real machine.
- Run more than 3 repetitions for E6: differences below about 5% are within noise there.
