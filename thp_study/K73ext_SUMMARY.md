# K73ext - THP configurations on the external benchmarks (K73ext_clean, kernel of the runs: 7.3.8-thp73)

Runs: 60 ok.
Values are `median(config) / median(clean__never)` over repetitions; `huge_MiB` is the absolute
median peak AnonHugePages. Time-like metrics: < 1 is faster. `_rps` / `GUPS`: > 1 is better.

## gups

| config                     |   gups_GUPS |   gups_update_s |   huge_MiB |
|:---------------------------|------------:|----------------:|-----------:|
| clean__never               |       1     |           1     |          0 |
| clean__always              |       1.541 |           0.649 |       8190 |
| clean__interpose_selective |       1.565 |           0.639 |       8192 |
| clean__madvise_optin       |       1.576 |           0.635 |       8190 |

## gapbs

| config                     |   gapbs_bfs_trial_s |   gapbs_cc_trial_s |   gapbs_pr_trial_s |   huge_MiB |
|:---------------------------|--------------------:|-------------------:|-------------------:|-----------:|
| clean__never               |               1     |              1     |              1     |          0 |
| clean__always              |               0.902 |              0.73  |              0.649 |       4500 |
| clean__interpose_selective |               3.133 |              1.536 |              0.76  |       4506 |
| clean__madvise_optin       |               0.889 |              0.714 |              0.683 |       4502 |

## redis

| config                     |   redis_GET_p99_ms |   redis_GET_rps |   redis_LPUSH_p99_ms |   redis_LPUSH_rps |   redis_LRANGE_100_p99_ms |   redis_LRANGE_100_rps |   redis_SET_p99_ms |   redis_SET_rps |   redis_fork_ms |   redis_rss_MiB |   huge_MiB |
|:---------------------------|-------------------:|----------------:|---------------------:|------------------:|--------------------------:|-----------------------:|-------------------:|----------------:|----------------:|----------------:|-----------:|
| clean__never               |              1     |           1     |                1     |             1     |                     1     |                  1     |              1     |           1     |           1     |           1     |          0 |
| clean__always              |              0.974 |           0.999 |                1.135 |             1.008 |                     0.978 |                  1.004 |              0.974 |           1.03  |           0.126 |           1.006 |       3140 |
| clean__interpose_selective |              0.921 |           1.015 |                2.125 |             0.575 |                     1.528 |                  1.02  |              1.845 |           0.972 |           0.132 |           1.002 |       3106 |
| clean__madvise_optin       |              1.026 |           0.963 |                1.124 |             1.006 |                     0.989 |                  1.017 |              1.185 |           1.024 |           0.125 |           1.006 |       3162 |

## graphbench

| config                     |   graphbench_algoreas_epoch_s |   graphbench_quotes_epoch_s |   huge_MiB |
|:---------------------------|------------------------------:|----------------------------:|-----------:|
| clean__never               |                         1     |                       1     |          0 |
| clean__always              |                         1.008 |                       0.589 |       7264 |
| clean__interpose_selective |                        29.848 |                       8.54  |       7532 |
| clean__madvise_optin       |                         0.969 |                       0.581 |       7428 |

## fleetbench (geomean cpu_time ratio per suite; < 1 is faster)

| config                     |   compression |   hashing |   libc |   proto |   rpc |   simd |   stl |   swissmap |   tcmalloc |   ALL |
|:---------------------------|--------------:|----------:|-------:|--------:|------:|-------:|------:|-----------:|-----------:|------:|
| clean__never               |         1     |     1     |  1     |   1     | 1     |  1     | 1     |      1     |      1     | 1     |
| clean__always              |         1.004 |     0.85  |  0.787 |   1.002 | 1.001 |  1.048 | 0.855 |      0.672 |      0.813 | 0.892 |
| clean__interpose_selective |         1.009 |     0.926 |  0.829 |   0.996 | 1.004 |  1.011 | 1.002 |      0.926 |      0.997 | 0.943 |
| clean__madvise_optin       |         0.986 |     0.958 |  0.981 |   1     | 0.993 |  0.994 | 0.985 |      0.974 |      0.967 | 0.981 |

## TLB, page faults and memory per case

`dTLB miss %` = (load + store misses) / (loads + stores), user + kernel (perf did not restrict the events to user space), whole process; `dTLB misses` and `page faults` are ratios vs clean__never (< 1: fewer); `RSS MiB` = median peak resident set of the largest measured process; `huge MiB` = median peak AnonHugePages. Summed over the case's processes (gapbs bfs/pr/cc, fleetbench suites, graphbench models).

### gups

| config                     |   dTLB miss % |   dTLB misses (ratio) |   RSS MiB |   huge MiB |
|:---------------------------|--------------:|----------------------:|----------:|-----------:|
| clean__never               |        32.468 |                 1     |   8193.06 |          0 |
| clean__always              |        21.814 |                 0.666 |   8193.06 |       8190 |
| clean__interpose_selective |        22.123 |                 0.675 |   8195.13 |       8192 |
| clean__madvise_optin       |        22.126 |                 0.674 |   8193.03 |       8190 |

### gapbs

| config                     |   dTLB miss % |   dTLB misses (ratio) |   page faults (ratio) |   RSS MiB |   huge MiB |
|:---------------------------|--------------:|----------------------:|----------------------:|----------:|-----------:|
| clean__never               |        26.485 |                 1     |                 1     |   4511.12 |          0 |
| clean__always              |         1.639 |                 0.052 |                 0.006 |   4511.17 |       4500 |
| clean__interpose_selective |         2.391 |                 0.118 |                 1.001 |   4512.13 |       4506 |
| clean__madvise_optin       |         7.173 |                 0.229 |                 0.004 |   4511.12 |       4502 |

### redis

| config                     |   dTLB miss % |   dTLB misses (ratio) |   page faults (ratio) |   RSS MiB |   huge MiB |
|:---------------------------|--------------:|----------------------:|----------------------:|----------:|-----------:|
| clean__never               |         0.089 |                 1     |                 1     |   3184.61 |          0 |
| clean__always              |         0.041 |                 0.456 |                 0.041 |   3204.75 |       3140 |
| clean__interpose_selective |         0.113 |                 1.366 |                 0.651 |   3175.02 |       3106 |
| clean__madvise_optin       |         0.039 |                 0.437 |                 0.048 |   3202.68 |       3162 |

### graphbench

| config                     |   dTLB miss % |   dTLB misses (ratio) |   page faults (ratio) |   RSS MiB |   huge MiB |
|:---------------------------|--------------:|----------------------:|----------------------:|----------:|-----------:|
| clean__never               |         0.136 |                 1     |                 1     |   7757.69 |          0 |
| clean__always              |         0.044 |                 0.273 |                 0.048 |   7770.3  |       7264 |
| clean__interpose_selective |         0.702 |                 8.373 |                 1.298 |   8042.98 |       7532 |
| clean__madvise_optin       |         0.056 |                 0.341 |                 0.029 |   7761.26 |       7428 |

### fleetbench

| config                     |   dTLB miss % |   dTLB misses (ratio) |   page faults (ratio) |   RSS MiB |   huge MiB |
|:---------------------------|--------------:|----------------------:|----------------------:|----------:|-----------:|
| clean__never               |         0.442 |                 1     |                 1     |   2589.24 |        194 |
| clean__always              |         0.118 |                 0.249 |                 0.008 |   2578.91 |       2568 |
| clean__interpose_selective |         0.311 |                 0.708 |                 0.565 |   2572.3  |       2462 |
| clean__madvise_optin       |         0.431 |                 0.994 |                 0.994 |   2567.8  |        194 |

## Interposer counters (absolute medians per run, summed over the case's processes)

| case       | config                     |   bpf_published |   collapse_backoffs |   create_failures |   created |   failed_regions |   mremap_merges |   peak_live_MiB |   promoted_regions |
|:-----------|:---------------------------|----------------:|--------------------:|------------------:|----------:|-----------------:|----------------:|----------------:|-------------------:|
| fleetbench | clean__interpose_selective |               0 |                   0 |                 0 |        13 |                0 |               0 |            4096 |               1471 |
| gapbs      | clean__interpose_selective |               0 |                  89 |                 0 |        55 |                8 |               0 |            4518 |               8222 |
| graphbench | clean__interpose_selective |               0 |               15135 |                 0 |      5150 |              225 |               0 |            8154 |              47217 |
| gups       | clean__interpose_selective |               0 |                   0 |                 0 |         1 |                0 |               0 |            8194 |               4096 |
| redis      | clean__interpose_selective |               0 |                  21 |                 0 |        39 |                2 |               0 |            3454 |               1593 |

## Absolute baseline (clean__never)

| case       | metric                      |     median |   n |
|:-----------|:----------------------------|-----------:|----:|
| fleetbench | huge_MiB                    |    194     |   3 |
| gapbs      | gapbs_bfs_trial_s           |      0.183 |   3 |
| gapbs      | gapbs_cc_trial_s            |      0.383 |   3 |
| gapbs      | gapbs_pr_trial_s            |      5.666 |   3 |
| gapbs      | huge_MiB                    |      0     |   3 |
| graphbench | graphbench_algoreas_epoch_s |      1.056 |   3 |
| graphbench | graphbench_quotes_epoch_s   |      4.707 |   3 |
| graphbench | huge_MiB                    |      0     |   3 |
| gups       | gups_GUPS                   |      0.015 |   3 |
| gups       | gups_update_s               |     72.108 |   3 |
| gups       | huge_MiB                    |      0     |   3 |
| redis      | huge_MiB                    |      0     |   3 |
| redis      | redis_GET_p99_ms            |      0.303 |   3 |
| redis      | redis_GET_rps               | 135759     |   3 |
| redis      | redis_LPUSH_p99_ms          |      0.711 |   3 |
| redis      | redis_LPUSH_rps             | 131752     |   3 |
| redis      | redis_LRANGE_100_p99_ms     |      0.743 |   3 |
| redis      | redis_LRANGE_100_rps        |  35407     |   3 |
| redis      | redis_SET_p99_ms            |      0.303 |   3 |
| redis      | redis_SET_rps               | 134753     |   3 |
| redis      | redis_fork_ms               |     45.683 |   3 |
| redis      | redis_rss_MiB               |   3152.36  |   3 |
