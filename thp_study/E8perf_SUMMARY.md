# E8perf - THP configurations on the external benchmarks (E8perf_clean, kernel of the runs: 6.17.0-bpf-fault+)

Runs: 75 ok.
Values are `median(config) / median(clean__never)` over repetitions; `huge_MiB` is the absolute
median peak AnonHugePages. Time-like metrics: < 1 is faster. `_rps` / `GUPS`: > 1 is better.

## gups

| config                     |   gups_GUPS |   gups_update_s |   huge_MiB |
|:---------------------------|------------:|----------------:|-----------:|
| clean__never               |       1     |           1     |          0 |
| clean__always              |       1.684 |           0.594 |       8190 |
| clean__interpose_bpf       |       1.574 |           0.635 |       8192 |
| clean__interpose_selective |       1.574 |           0.635 |       8192 |
| clean__madvise_optin       |       1.644 |           0.609 |       8190 |

## gapbs

| config                     |   gapbs_bfs_trial_s |   gapbs_cc_trial_s |   gapbs_pr_trial_s |   huge_MiB |
|:---------------------------|--------------------:|-------------------:|-------------------:|-----------:|
| clean__never               |               1     |              1     |              1     |          0 |
| clean__always              |               0.907 |              0.716 |              0.649 |       4500 |
| clean__interpose_bpf       |               1.191 |              0.916 |              0.668 |       4506 |
| clean__interpose_selective |               3.085 |              1.53  |              0.752 |       4506 |
| clean__madvise_optin       |               0.894 |              0.727 |              0.635 |       4500 |

## redis

| config                     |   redis_GET_p99_ms |   redis_GET_rps |   redis_LPUSH_p99_ms |   redis_LPUSH_rps |   redis_LRANGE_100_p99_ms |   redis_LRANGE_100_rps |   redis_SET_p99_ms |   redis_SET_rps |   redis_fork_ms |   redis_rss_MiB |   huge_MiB |
|:---------------------------|-------------------:|----------------:|---------------------:|------------------:|--------------------------:|-----------------------:|-------------------:|----------------:|----------------:|----------------:|-----------:|
| clean__never               |                  1 |           1     |                1     |             1     |                     1     |                  1     |              1     |           1     |           1     |           1     |          0 |
| clean__always              |                  1 |           0.988 |                1.154 |             0.976 |                     1     |                  0.981 |              0.944 |           1.01  |           0.116 |           1.006 |       3164 |
| clean__interpose_bpf       |                  1 |           1.009 |                1.935 |             0.962 |                     1.052 |                  1.005 |              0.944 |           1.006 |           0.153 |           1.003 |       3102 |
| clean__interpose_selective |                  1 |           0.997 |                2.453 |             0.565 |                     0.948 |                  0.985 |              2.003 |           0.943 |           0.161 |           1.001 |       3086 |
| clean__madvise_optin       |                  1 |           1.003 |                1.165 |             0.991 |                     0.711 |                  0.979 |              0.944 |           1.012 |           0.119 |           1.005 |       3152 |

## graphbench

| config                     |   graphbench_algoreas_epoch_s |   graphbench_quotes_epoch_s |   huge_MiB |
|:---------------------------|------------------------------:|----------------------------:|-----------:|
| clean__never               |                         1     |                       1     |          0 |
| clean__always              |                         1.004 |                       0.609 |       7242 |
| clean__interpose_bpf       |                         5.756 |                       1.345 |       4070 |
| clean__interpose_selective |                        31.788 |                       9.079 |       7514 |
| clean__madvise_optin       |                         0.948 |                       0.607 |       7424 |

## fleetbench (geomean cpu_time ratio per suite; < 1 is faster)

| config                     |   compression |   hashing |   libc |   proto |   rpc |   simd |   stl |   swissmap |   tcmalloc |   ALL |
|:---------------------------|--------------:|----------:|-------:|--------:|------:|-------:|------:|-----------:|-----------:|------:|
| clean__never               |         1     |     1     |  1     |   1     | 1     |  1     | 1     |      1     |      1     | 1     |
| clean__always              |         1.004 |     0.824 |  0.802 |   0.953 | 0.969 |  0.998 | 0.83  |      0.722 |      0.842 | 0.885 |
| clean__interpose_bpf       |         0.999 |     0.986 |  0.829 |   0.977 | 0.988 |  0.975 | 1.005 |      0.872 |      1.012 | 0.941 |
| clean__interpose_selective |         1.007 |     0.991 |  0.819 |   0.98  | 0.997 |  0.978 | 1.001 |      0.844 |      0.968 | 0.938 |
| clean__madvise_optin       |         1     |     1.012 |  1     |   0.988 | 0.993 |  0.971 | 1.004 |      0.992 |      1.018 | 0.997 |

## TLB, page faults and memory per case

`dTLB miss %` = (load + store misses) / (loads + stores), user + kernel (perf did not restrict the events to user space), whole process; `dTLB misses` and `page faults` are ratios vs clean__never (< 1: fewer); `RSS MiB` = median peak resident set of the largest measured process; `huge MiB` = median peak AnonHugePages. Summed over the case's processes (gapbs bfs/pr/cc, fleetbench suites, graphbench models).

### gups

| config                     |   dTLB miss % |   dTLB misses (ratio) |   RSS MiB |   huge MiB |
|:---------------------------|--------------:|----------------------:|----------:|-----------:|
| clean__never               |        32.495 |                 1     |   8193.05 |          0 |
| clean__always              |        21.717 |                 0.661 |   8193.05 |       8190 |
| clean__interpose_bpf       |        20.788 |                 0.688 |   8198.43 |       8192 |
| clean__interpose_selective |        22.445 |                 0.684 |   8195.13 |       8192 |
| clean__madvise_optin       |        22.243 |                 0.677 |   8193.02 |       8190 |

### gapbs

| config                     |   dTLB miss % |   dTLB misses (ratio) |   page faults (ratio) |   RSS MiB |   huge MiB |
|:---------------------------|--------------:|----------------------:|----------------------:|----------:|-----------:|
| clean__never               |        26.982 |                 1     |                 1     |   4511.12 |          0 |
| clean__always              |         3.867 |                 0.124 |                 0.006 |   4511.1  |       4500 |
| clean__interpose_bpf       |         2.215 |                 0.087 |                 0.955 |   4515.66 |       4506 |
| clean__interpose_selective |         2.298 |                 0.108 |                 1     |   4512.16 |       4506 |
| clean__madvise_optin       |         0.597 |                 0.019 |                 0.004 |   4511.14 |       4500 |

### redis

| config                     |   dTLB miss % |   dTLB misses (ratio) |   page faults (ratio) |   RSS MiB |   huge MiB |
|:---------------------------|--------------:|----------------------:|----------------------:|----------:|-----------:|
| clean__never               |         0.091 |                 1     |                 1     |   3183.04 |          0 |
| clean__always              |         0.047 |                 0.504 |                 0.035 |   3200.97 |       3164 |
| clean__interpose_bpf       |         0.056 |                 0.639 |                 0.542 |   3192.18 |       3102 |
| clean__interpose_selective |         0.111 |                 1.292 |                 0.747 |   3180.24 |       3086 |
| clean__madvise_optin       |         0.046 |                 0.496 |                 0.047 |   3200.64 |       3152 |

### graphbench

| config                     |   dTLB miss % |   dTLB misses (ratio) |   page faults (ratio) |   RSS MiB |   huge MiB |
|:---------------------------|--------------:|----------------------:|----------------------:|----------:|-----------:|
| clean__never               |         0.137 |                 1     |                 1     |   7754.79 |          0 |
| clean__always              |         0.045 |                 0.283 |                 0.048 |   7766.81 |       7242 |
| clean__interpose_bpf       |         0.145 |                 1.298 |                 1.3   |   7758.45 |       4070 |
| clean__interpose_selective |         0.703 |                 8.485 |                 1.298 |   8039.87 |       7514 |
| clean__madvise_optin       |         0.056 |                 0.346 |                 0.029 |   7758.82 |       7424 |

### fleetbench

| config                     |   dTLB miss % |   dTLB misses (ratio) |   page faults (ratio) |   RSS MiB |   huge MiB |
|:---------------------------|--------------:|----------------------:|----------------------:|----------:|-----------:|
| clean__never               |         0.443 |                 1     |                 1     |   2588.84 |        194 |
| clean__always              |         0.107 |                 0.232 |                 0.008 |   2576.98 |       2568 |
| clean__interpose_bpf       |         0.282 |                 0.644 |                 0.603 |   2596.68 |       2504 |
| clean__interpose_selective |         0.31  |                 0.708 |                 0.564 |   2572.31 |       2462 |
| clean__madvise_optin       |         0.436 |                 1.007 |                 0.996 |   2589.2  |        194 |

## Interposer counters (absolute medians per run, summed over the case's processes)

| case       | config                     |   bpf_published |   collapse_backoffs |   create_failures |   created |   failed_regions |   mremap_merges |   peak_live_MiB |   promoted_regions |
|:-----------|:---------------------------|----------------:|--------------------:|------------------:|----------:|-----------------:|----------------:|----------------:|-------------------:|
| fleetbench | clean__interpose_bpf       |            1955 |                   5 |                 0 |        14 |                0 |               0 |            5120 |               1955 |
| fleetbench | clean__interpose_selective |               0 |                  39 |                 0 |        13 |                1 |               0 |            4096 |               1464 |
| gapbs      | clean__interpose_bpf       |            8230 |                   9 |                 0 |        55 |                1 |               0 |            4518 |               8171 |
| gapbs      | clean__interpose_selective |               0 |                 290 |                 0 |        55 |               22 |               0 |            4518 |               8208 |
| graphbench | clean__interpose_bpf       |           47393 |                1122 |                 0 |      5150 |               39 |               0 |            8154 |              19736 |
| graphbench | clean__interpose_selective |               0 |               18104 |                 0 |      5150 |              435 |               0 |            8154 |              47007 |
| gups       | clean__interpose_bpf       |            4096 |                   1 |                 0 |         1 |                0 |               0 |            8194 |               4096 |
| gups       | clean__interpose_selective |               0 |                  52 |                 0 |         1 |                0 |               0 |            8194 |               4096 |
| redis      | clean__interpose_bpf       |            1596 |                 129 |                 0 |        39 |                3 |               0 |            3454 |               1593 |
| redis      | clean__interpose_selective |               0 |                 565 |                 0 |        39 |               16 |               0 |            3454 |               1579 |

## Absolute baseline (clean__never)

| case       | metric                      |     median |   n |
|:-----------|:----------------------------|-----------:|----:|
| fleetbench | huge_MiB                    |    194     |   3 |
| gapbs      | gapbs_bfs_trial_s           |      0.182 |   3 |
| gapbs      | gapbs_cc_trial_s            |      0.382 |   3 |
| gapbs      | gapbs_pr_trial_s            |      5.712 |   3 |
| gapbs      | huge_MiB                    |      0     |   3 |
| graphbench | graphbench_algoreas_epoch_s |      1.063 |   3 |
| graphbench | graphbench_quotes_epoch_s   |      4.582 |   3 |
| graphbench | huge_MiB                    |      0     |   3 |
| gups       | gups_GUPS                   |      0.014 |   3 |
| gups       | gups_update_s               |     74.861 |   3 |
| gups       | huge_MiB                    |      0     |   3 |
| redis      | huge_MiB                    |      0     |   3 |
| redis      | redis_GET_p99_ms            |      0.263 |   3 |
| redis      | redis_GET_rps               | 134336     |   3 |
| redis      | redis_LPUSH_p99_ms          |      0.727 |   3 |
| redis      | redis_LPUSH_rps             | 132345     |   3 |
| redis      | redis_LRANGE_100_p99_ms     |      1.079 |   3 |
| redis      | redis_LRANGE_100_rps        |  36313.5   |   3 |
| redis      | redis_SET_p99_ms            |      0.287 |   3 |
| redis      | redis_SET_rps               | 134662     |   3 |
| redis      | redis_fork_ms               |     52.279 |   3 |
| redis      | redis_rss_MiB               |   3150.92  |   3 |
