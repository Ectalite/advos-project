# E10 - THP configurations on the external benchmarks (E10_external, kernel of the runs: 6.17.0-bpf-fault+)

Runs: 48 ok.
Values are `median(config) / median(clean__glibc__never)` over repetitions; `huge_MiB` is the absolute
median peak AnonHugePages. Time-like metrics: < 1 is faster. `_rps` / `GUPS`: > 1 is better.

## gups

| config                               |   gups_GUPS |   gups_update_s |   huge_MiB |
|:-------------------------------------|------------:|----------------:|-----------:|
| clean__glibc__never                  |       1     |           1     |          0 |
| clean__glibc__always                 |       1.541 |           0.649 |       8190 |
| clean__glibc__interpose_selective    |       1.532 |           0.653 |       8192 |
| clean__glibc__madvise                |       1.028 |           0.973 |          0 |
| clean__tcmalloc__always              |       1.472 |           0.679 |       8212 |
| clean__tcmalloc__interpose_selective |       1.438 |           0.695 |       8192 |
| clean__tcmalloc__madvise             |       0.965 |           1.036 |          0 |
| clean__tcmalloc__never               |       0.961 |           1.041 |          0 |

## gapbs

| config                               |   gapbs_bfs_trial_s |   gapbs_cc_trial_s |   gapbs_pr_trial_s |   huge_MiB |
|:-------------------------------------|--------------------:|-------------------:|-------------------:|-----------:|
| clean__glibc__never                  |               1     |              1     |              1     |          0 |
| clean__glibc__always                 |               0.908 |              0.738 |              0.652 |       4500 |
| clean__glibc__interpose_selective    |               1.998 |              1.187 |              0.705 |       4506 |
| clean__glibc__madvise                |               0.995 |              1     |              1.019 |          0 |
| clean__tcmalloc__always              |               0.879 |              0.724 |              0.648 |       4544 |
| clean__tcmalloc__interpose_selective |               0.905 |              0.932 |              1.211 |       3994 |
| clean__tcmalloc__madvise             |               0.919 |              0.939 |              1.027 |          0 |
| clean__tcmalloc__never               |               0.919 |              0.946 |              1.008 |          0 |

## TLB, page faults and memory per case

`dTLB miss %` = (load + store misses) / (loads + stores), user space, whole process; `dTLB misses` and `page faults` are ratios vs clean__glibc__never (< 1: fewer); `RSS MiB` = median peak resident set of the largest measured process; `huge MiB` = median peak AnonHugePages. Summed over the case's processes (gapbs bfs/pr/cc, fleetbench suites, graphbench models).

### gups

| config                               |   RSS MiB |   huge MiB |
|:-------------------------------------|----------:|-----------:|
| clean__glibc__never                  |   8193.05 |          0 |
| clean__glibc__always                 |   8193.05 |       8190 |
| clean__glibc__interpose_selective    |   8195.13 |       8192 |
| clean__glibc__madvise                |   8193.05 |          0 |
| clean__tcmalloc__always              |   8218.19 |       8212 |
| clean__tcmalloc__interpose_selective |   8210.18 |       8192 |
| clean__tcmalloc__madvise             |   8208.92 |          0 |
| clean__tcmalloc__never               |   8208.93 |          0 |

### gapbs

| config                               |   RSS MiB |   huge MiB |
|:-------------------------------------|----------:|-----------:|
| clean__glibc__never                  |   4511.16 |          0 |
| clean__glibc__always                 |   4511.17 |       4500 |
| clean__glibc__interpose_selective    |   4512.11 |       4506 |
| clean__glibc__madvise                |   4511.14 |          0 |
| clean__tcmalloc__always              |   4550.82 |       4544 |
| clean__tcmalloc__interpose_selective |   4539.86 |       3994 |
| clean__tcmalloc__madvise             |   4538.94 |          0 |
| clean__tcmalloc__never               |   4538.98 |          0 |

## Interposer counters (absolute medians per run, summed over the case's processes)

| case   | config                               |   bpf_published |   collapse_backoffs |   create_failures |   created |   failed_regions |   mremap_merges |   peak_live_MiB |   promoted_regions |
|:-------|:-------------------------------------|----------------:|--------------------:|------------------:|----------:|-----------------:|----------------:|----------------:|-------------------:|
| gapbs  | clean__glibc__interpose_selective    |               0 |                 110 |                 0 |        55 |                8 |               0 |            4518 |               8222 |
| gapbs  | clean__tcmalloc__interpose_selective |               0 |                  53 |                 0 |         4 |                0 |               0 |            5020 |               5991 |
| gups   | clean__glibc__interpose_selective    |               0 |                  43 |                 0 |         1 |                0 |               0 |            8194 |               4096 |
| gups   | clean__tcmalloc__interpose_selective |               0 |                  48 |                 0 |         1 |                0 |               0 |            8194 |               4096 |

## Absolute baseline (clean__glibc__never)

| case   | metric            |   median |   n |
|:-------|:------------------|---------:|----:|
| gapbs  | gapbs_bfs_trial_s |    0.183 |   3 |
| gapbs  | gapbs_cc_trial_s  |    0.382 |   3 |
| gapbs  | gapbs_pr_trial_s  |    5.835 |   3 |
| gapbs  | huge_MiB          |    0     |   3 |
| gups   | gups_GUPS         |    0.014 |   3 |
| gups   | gups_update_s     |   75.407 |   3 |
| gups   | huge_MiB          |    0     |   3 |
