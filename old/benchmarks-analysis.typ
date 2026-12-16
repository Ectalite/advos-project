== Benchmark Analysis

We chose three workloads that stress transparent huge pages (THP) in different ways. For each one we describe how the main THP policies (`always`, `madvise`, `never`, together with the `defrag` and `khugepaged` settings) are expected to affect it, and why it is useful when designing our own policy.

=== redis-benchmark

*Workload.* `redis-benchmark` sends many `GET`/`SET` requests (and other commands) to a Redis server. Redis is a single-threaded, in-memory key-value store whose dataset is spread over a large heap. Requests touch keys almost at random, and the server periodically `fork()`s a child to write snapshots (RDB) or rewrite its log (AOF). This workload was also used to evaluate the hugepage-aware TCMalloc allocator (Hunter et al., OSDI'21).

*Impact of THP policies.*
- `always`: random key lookups over a large heap cause many TLB misses, so 2 MiB pages can raise throughput. However, after a `fork()`, a write to a single byte copies a whole 2 MiB page instead of 4 KiB. This makes copy-on-write much more expensive, and it shows up as latency spikes and higher memory use during snapshots. Synchronous compaction on page faults (`defrag=always`) adds more tail latency. Sparse or freed allocations can also leave huge pages partly used (memory bloat).
- `madvise`: Redis does not `madvise` its heap by default, so it behaves almost like `never` unless the allocator asks for huge pages.
- `never`: latency during persistence stays predictable, but the TLB benefit is lost. This is why the Redis documentation recommends disabling THP.

*Why it is interesting.* Redis shows the main THP trade-off in a single program: throughput benefits from huge pages, while tail latency and memory use suffer from them (copy-on-write after `fork()`, compaction stalls, bloat). A good policy should keep huge pages for the hot, read-mostly part of the heap and avoid their costs around `fork()`. Latency percentiles (p99/p99.9) from `redis-benchmark` measure this directly.

=== Fleetbench

*Workload.* #link("https://github.com/google/fleetbench")[Fleetbench] is Google's suite of microbenchmarks for the "datacenter tax": the common library code that runs in all fleet services. It covers protobuf serialization, hashing and SwissMap hash tables, compression (Snappy, Zstd), `memcpy`/`memcmp`-style libc functions, string/`Cord` handling and TCMalloc. Its inputs follow access patterns and size distributions measured in production.

*Impact of THP policies.*
- These kernels mostly work on short-lived buffers and many small objects, managed by TCMalloc. TCMalloc is already hugepage-aware: it packs allocations into 2 MiB regions and gives memory back to the OS in hugepage-sized units.
- With `always`, most of the benefit comes from fewer iTLB/dTLB misses for code and allocator metadata. Hash table and protobuf benchmarks with large working sets should improve the most, while purely streaming kernels such as `memcpy` and compression should change little.
- With `madvise`, results depend on whether the allocator or the binary requests huge pages. This shows how much an application-aware allocator can do without kernel-wide THP.
- With `never`, TCMalloc's hugepage packing is useless, which gives a baseline for the cost of 4 KiB pages on fleet-wide code.

*Why it is interesting.* Fleetbench represents workloads that, at datacenter scale, account for a large share of CPU cycles. Even a gain of a few percent matters there. It checks that our policy does not hurt small-object, allocator-heavy code. It also lets us study how a kernel policy interacts with a user-space allocator that already manages huge pages. In addition, its many small, separate benchmarks make it easy to see which kinds of memory access benefit from huge pages.

=== GraphBench

*Workload.* GraphBench (Stoll et al., arXiv:2512.04475) is a benchmark suite for graph machine learning. It covers social networks, chip and circuit design, SAT solving, combinatorial optimization, algorithmic reasoning and weather forecasting. It trains message-passing neural networks and graph transformers on node-, edge- and graph-level tasks, and on generative tasks. For memory management this means large graph structures (adjacency lists, feature matrices) of many gigabytes, irregular memory accesses that follow the edges, and frequent allocations of large tensors by the framework.

*Impact of THP policies.*
- Gathering neighbor features has poor spatial locality, so TLB reach often limits performance on large graphs. `always` (or `madvise` on the tensor allocator's regions) should reduce page walks a lot and speed up each training epoch.
- The large, long-lived dataset buffers are well suited to huge pages, while short-lived intermediate tensors can make the system fragment and compact often. Depending on `defrag` (`always` vs. `defer`), this shows up as either allocation stalls or a late upgrade by `khugepaged`.
- On memory-constrained machines, huge pages for sparsely used buffers can increase memory use and cause earlier reclaim or OOM. With `never`, memory use is lowest but page-walk overhead is highest.

*Why it is interesting.* GraphBench represents modern data-intensive and machine-learning workloads, which neither Redis nor Fleetbench covers. Its datasets range from small molecular-style graphs to very large real-world graphs, so we can see at which working-set size huge pages start to pay off. It also contains both long-lived and short-lived memory regions in the same process. A policy that tells these two kinds of regions apart (for example based on region size, lifetime or access density) is exactly what we want to design and evaluate.

=== Reference workloads: GAPBS and GUPS

The three workloads above are the ones we use to evaluate our policy, because they represent real software. Two additional, simpler workloads serve as *reference points*. They are not used to judge the policy. Instead, they help us interpret the results of the real workloads and compare them with previous work on huge pages and TLBs.

*GAPBS.* The #link("https://github.com/sbeamer/gapbs")[GAP Benchmark Suite] contains six graph algorithms written in C++ with OpenMP: BFS, PageRank, connected components, betweenness centrality, shortest paths and triangle counting. It runs on synthetic graphs whose size is set by a single parameter (`-g N` creates a graph with $2^N$ vertices). The graph is stored as large arrays allocated once and kept for the whole run, and the algorithms read them in an irregular order that follows the edges. Under `always`, these arrays are backed by huge pages and TLB misses drop. Under `never`, page walks are expected to take a large share of the run time. Since there are few allocations after loading, fragmentation and memory bloat stay low, so the `defrag` setting should matter little. GAPBS does the same kind of memory access as GraphBench, but without the Python and PyTorch layers. If both workloads react to a policy in the same way, we know that GraphBench's behaviour comes from the graph accesses and not from the framework. Because we can scale the working set freely, GAPBS also tells us from which size huge pages start to pay off.

*GUPS.* GUPS (giga-updates per second) does random read-modify-write updates to one large table. It has almost no locality, so nearly every access misses the TLB. This is the case where huge pages give the most benefit: `always` should improve it the most and `never` should make it slowest. It is not a realistic program, but it measures the *maximum* gain that huge pages can bring on our machines. It also shows how quickly `khugepaged` turns the table into huge pages when only `madvise` or `defer` is set.

*Why we include them.* For each real workload, we can then say how much of the maximum possible gain it reaches (compared with GUPS), and whether its behaviour matches that of a simple, well-understood program (compared with GAPBS). Both are also widely used in earlier papers on huge pages and page tables, so our numbers can be compared with theirs. The conclusions of this project are drawn only from the real workloads.

=== Summary

Together, the three main benchmarks cover three different behaviours: a latency-sensitive server that uses `fork()` (Redis), small-object code that relies on a hugepage-aware allocator (Fleetbench), and irregular accesses over a large working set (GraphBench). No single system-wide THP setting is best for all three. This is the motivation for a policy that adapts to each workload. GAPBS and GUPS are only reference points, used to put these results in context.
