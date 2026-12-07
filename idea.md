# Ideas

## Possible existing benchmarks we could use

- redis-benchmark used by https://www.usenix.org/system/files/osdi21-hunter.pdf
- github.com/google/fleetbench -> represents datacenter-tax workloads
- https://arxiv.org/pdf/2512.04475 (asked by TA)
- Maybe: tools/testing/selftests/mm in the Linux tree, and Mel Gorman’s mmtests measure THP allocation, compaction, and fragmentation behaviour

## Where to run benchmarks ?

- AWS gravitron (arm) ? 100$ free tier -> a1.metal instance 0.3645$/hour -> about 274hours for free / 16cpus / 32gib ram
- AWS x86 -> c6g.metal 1.2180$/hour -> about 82 hours 
  64 cpus / 128 gib ram
- intel x86 old server at home free