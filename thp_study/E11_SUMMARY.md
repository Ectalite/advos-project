# E11 - THP configurations on the external benchmarks (E11_external, kernel of the runs: 6.17.0-bpf-fault+)

Runs: 36 ok.
Values are `median(config) / median(clean__never)` over repetitions; `huge_MiB` is the absolute
median peak AnonHugePages. Time-like metrics: < 1 is faster. `_rps` / `GUPS`: > 1 is better.

## gapbs

| config                         |   gapbs_bfs_trial_s |   gapbs_cc_trial_s |   gapbs_pr_trial_s |   huge_MiB |
|:-------------------------------|--------------------:|-------------------:|-------------------:|-----------:|
| clean__t1__always              |                 nan |                nan |                nan |       4500 |
| clean__t1__interpose_selective |                 nan |                nan |                nan |       4506 |
| clean__t1__never               |                 nan |                nan |                nan |          0 |
| clean__t2__always              |                 nan |                nan |                nan |       4500 |
| clean__t2__interpose_selective |                 nan |                nan |                nan |       4506 |
| clean__t2__never               |                 nan |                nan |                nan |          0 |
| clean__t4__always              |                 nan |                nan |                nan |       4500 |
| clean__t4__interpose_selective |                 nan |                nan |                nan |       4506 |
| clean__t4__never               |                 nan |                nan |                nan |          0 |
| clean__t8__always              |                 nan |                nan |                nan |       4500 |
| clean__t8__interpose_selective |                 nan |                nan |                nan |       4506 |
| clean__t8__never               |                 nan |                nan |                nan |          0 |

## TLB, page faults and memory per case

`dTLB miss %` = (load + store misses) / (loads + stores), user space, whole process; `dTLB misses` and `page faults` are ratios vs clean__never (< 1: fewer); `RSS MiB` = median peak resident set of the largest measured process; `huge MiB` = median peak AnonHugePages. Summed over the case's processes (gapbs bfs/pr/cc, fleetbench suites, graphbench models).

### gapbs

| config                         |   RSS MiB |   huge MiB |
|:-------------------------------|----------:|-----------:|
| clean__t1__always              |   4511.04 |       4500 |
| clean__t1__interpose_selective |   4512.05 |       4506 |
| clean__t1__never               |   4511.11 |          0 |
| clean__t2__always              |   4511.08 |       4500 |
| clean__t2__interpose_selective |   4512.1  |       4506 |
| clean__t2__never               |   4511.12 |          0 |
| clean__t4__always              |   4511.14 |       4500 |
| clean__t4__interpose_selective |   4512.08 |       4506 |
| clean__t4__never               |   4511.14 |          0 |
| clean__t8__always              |   4511.14 |       4500 |
| clean__t8__interpose_selective |   4512.16 |       4506 |
| clean__t8__never               |   4511.09 |          0 |

## Interposer counters (absolute medians per run, summed over the case's processes)

| case   | config                         |   bpf_published |   collapse_backoffs |   create_failures |   created |   failed_regions |   mremap_merges |   peak_live_MiB |   promoted_regions |
|:-------|:-------------------------------|----------------:|--------------------:|------------------:|----------:|-----------------:|----------------:|----------------:|-------------------:|
| gapbs  | clean__t1__interpose_selective |               0 |                  93 |                 0 |        55 |                0 |               0 |            4518 |               8230 |
| gapbs  | clean__t2__interpose_selective |               0 |                1141 |                 0 |        55 |              165 |               0 |            4518 |               8065 |
| gapbs  | clean__t4__interpose_selective |               0 |                 513 |                 0 |        55 |               83 |               0 |            4518 |               8147 |
| gapbs  | clean__t8__interpose_selective |               0 |                 116 |                 0 |        55 |               10 |               0 |            4518 |               8220 |

## Absolute baseline (clean__never)

| case   | metric   | median   | n   |
|--------|----------|----------|-----|
