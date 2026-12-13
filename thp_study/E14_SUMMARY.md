# E14 - THP configurations on the external benchmarks (E14_external, kernel of the runs: 6.8.0-155-generic)

Runs: 60 ok.
Values are `median(config) / median(clean__never)` over repetitions; `huge_MiB` is the absolute
median peak AnonHugePages. Time-like metrics: < 1 is faster. `_rps` / `GUPS`: > 1 is better.

## gups

| config                              |   gups_GUPS |   gups_update_s |   huge_MiB |
|:------------------------------------|------------:|----------------:|-----------:|
| clean__never                        |       1     |           1     |          0 |
| clean__always                       |       1.624 |           0.616 |       8190 |
| clean__interpose_selective_t256_64  |       1.662 |           0.602 |       8192 |
| clean__interpose_selective_t384_256 |       1.609 |           0.622 |       8192 |

## gapbs

| config                              |   gapbs_bfs_trial_s |   gapbs_cc_trial_s |   gapbs_pr_trial_s |   huge_MiB |
|:------------------------------------|--------------------:|-------------------:|-------------------:|-----------:|
| clean__never                        |               1     |              1     |              1     |          0 |
| clean__always                       |               0.921 |              0.719 |              0.617 |       4500 |
| clean__interpose_selective_t256_64  |               1.952 |              1.096 |              0.699 |       4508 |
| clean__interpose_selective_t384_256 |               3.2   |              1.591 |              0.755 |       4506 |

## redis

| config                              |   redis_GET_p99_ms |   redis_GET_rps |   redis_LPUSH_p99_ms |   redis_LPUSH_rps |   redis_LRANGE_100_p99_ms |   redis_LRANGE_100_rps |   redis_SET_p99_ms |   redis_SET_rps |   redis_fork_ms |   redis_rss_MiB |   huge_MiB |
|:------------------------------------|-------------------:|----------------:|---------------------:|------------------:|--------------------------:|-----------------------:|-------------------:|----------------:|----------------:|----------------:|-----------:|
| clean__never                        |              1     |           1     |                1     |             1     |                     1     |                  1     |              1     |           1     |           1     |           1     |          0 |
| clean__always                       |              0.898 |           1.18  |                1.216 |             1.122 |                     1     |                  0.995 |              0.88  |           1.201 |           0.182 |           1.005 |       3160 |
| clean__interpose_selective_t256_64  |              0.877 |           1.189 |                2.207 |             0.884 |                     1.085 |                  1.029 |              1.341 |           1.175 |           0.203 |           1.003 |       3144 |
| clean__interpose_selective_t384_256 |              0.877 |           1.177 |                2.266 |             0.669 |                     0.968 |                  1.018 |              1.521 |           1.15  |           0.196 |           1.001 |       3118 |

## graphbench

| config                              |   graphbench_algoreas_epoch_s |   graphbench_quotes_epoch_s |   huge_MiB |
|:------------------------------------|------------------------------:|----------------------------:|-----------:|
| clean__never                        |                         1     |                       1     |          0 |
| clean__always                       |                         1.058 |                       0.687 |       7252 |
| clean__interpose_selective_t256_64  |                        22.362 |                       4.501 |       7386 |
| clean__interpose_selective_t384_256 |                        30.223 |                       8.453 |       7560 |

## fleetbench (geomean cpu_time ratio per suite; < 1 is faster)

| config                              |   compression |   hashing |   libc |   proto |   rpc |   simd |   stl |   swissmap |   tcmalloc |   ALL |
|:------------------------------------|--------------:|----------:|-------:|--------:|------:|-------:|------:|-----------:|-----------:|------:|
| clean__never                        |         1     |     1     |  1     |   1     | 1     |  1     | 1     |      1     |      1     | 1     |
| clean__always                       |         0.996 |     0.839 |  0.783 |   1.019 | 0.988 |  0.977 | 0.846 |      0.723 |      0.825 | 0.882 |
| clean__interpose_selective_t256_64  |         1.001 |     0.964 |  0.814 |   0.997 | 0.993 |  0.991 | 0.999 |      0.805 |      0.977 | 0.932 |
| clean__interpose_selective_t384_256 |         1.004 |     0.962 |  0.804 |   1.027 | 1.007 |  0.986 | 1.002 |      0.793 |      0.91  | 0.927 |

## TLB, page faults and memory per case

`dTLB miss %` = (load + store misses) / (loads + stores), user space, whole process; `dTLB misses` and `page faults` are ratios vs clean__never (< 1: fewer); `RSS MiB` = median peak resident set of the largest measured process; `huge MiB` = median peak AnonHugePages. Summed over the case's processes (gapbs bfs/pr/cc, fleetbench suites, graphbench models).

### gups

| config                              |   dTLB miss % |   dTLB misses (ratio) |   RSS MiB |   huge MiB |
|:------------------------------------|--------------:|----------------------:|----------:|-----------:|
| clean__never                        |        33.305 |                 1     |   8192.91 |          0 |
| clean__always                       |        23.156 |                 0.695 |   8192.91 |       8190 |
| clean__interpose_selective_t256_64  |        23.512 |                 0.706 |   8195.14 |       8192 |
| clean__interpose_selective_t384_256 |        23.359 |                 0.701 |   8195.14 |       8192 |

### gapbs

| config                              |   dTLB miss % |   dTLB misses (ratio) |   page faults (ratio) |   RSS MiB |   huge MiB |
|:------------------------------------|--------------:|----------------------:|----------------------:|----------:|-----------:|
| clean__never                        |        31.581 |                 1     |                 1     |   4511.07 |          0 |
| clean__always                       |         3.167 |                 0.1   |                 0.016 |   4511.14 |       4500 |
| clean__interpose_selective_t256_64  |         4.945 |                 0.157 |                 0.992 |   4513.32 |       4508 |
| clean__interpose_selective_t384_256 |         1.668 |                 0.053 |                 0.994 |   4512.14 |       4506 |

### redis

| config                              |   dTLB miss % |   dTLB misses (ratio) |   page faults (ratio) |   RSS MiB |   huge MiB |
|:------------------------------------|--------------:|----------------------:|----------------------:|----------:|-----------:|
| clean__never                        |         0.119 |                 1     |                 1     |   3183.68 |          0 |
| clean__always                       |         0.037 |                 0.307 |                 0.029 |   3200.5  |       3160 |
| clean__interpose_selective_t256_64  |         0.056 |                 0.515 |                 0.241 |   3193.66 |       3144 |
| clean__interpose_selective_t384_256 |         0.102 |                 0.924 |                 0.596 |   3175.03 |       3118 |

### graphbench

| config                              |   dTLB miss % |   dTLB misses (ratio) |   page faults (ratio) |   RSS MiB |   huge MiB |
|:------------------------------------|--------------:|----------------------:|----------------------:|----------:|-----------:|
| clean__never                        |         0.155 |                 1     |                 1     |   7912.04 |          0 |
| clean__always                       |         0.043 |                 0.281 |                 0.048 |   7765.25 |       7252 |
| clean__interpose_selective_t256_64  |         0.153 |                 1.077 |                 1.303 |   8039.15 |       7386 |
| clean__interpose_selective_t384_256 |         0.221 |                 1.573 |                 1.309 |   8070.06 |       7560 |

### fleetbench

| config                              |   dTLB miss % |   dTLB misses (ratio) |   page faults (ratio) |   RSS MiB |   huge MiB |
|:------------------------------------|--------------:|----------------------:|----------------------:|----------:|-----------:|
| clean__never                        |         0.464 |                 1     |                 1     |   2566.49 |        194 |
| clean__always                       |         0.133 |                 0.287 |                 0.008 |   2578.32 |       2568 |
| clean__interpose_selective_t256_64  |         0.3   |                 0.637 |                 0.435 |   2590.97 |       2506 |
| clean__interpose_selective_t384_256 |         0.297 |                 0.647 |                 0.565 |   2571.11 |       2462 |

## Interposer counters (absolute medians per run, summed over the case's processes)

| case       | config                              |   bpf_published |   collapse_backoffs |   create_failures |   created |   failed_regions |   mremap_merges |   peak_live_MiB |   promoted_regions |
|:-----------|:------------------------------------|----------------:|--------------------:|------------------:|----------:|-----------------:|----------------:|----------------:|-------------------:|
| fleetbench | clean__interpose_selective_t256_64  |               0 |                  25 |                 0 |        12 |                0 |               0 |            4096 |               1468 |
| fleetbench | clean__interpose_selective_t384_256 |               0 |                  16 |                 0 |        13 |                0 |               0 |            4096 |               1476 |
| gapbs      | clean__interpose_selective_t256_64  |               0 |                 200 |                 0 |        55 |                0 |               0 |            4518 |               8238 |
| gapbs      | clean__interpose_selective_t384_256 |               0 |                 190 |                 0 |        55 |                0 |               0 |            4518 |               8230 |
| graphbench | clean__interpose_selective_t256_64  |               0 |                6257 |                 0 |      5150 |                0 |               0 |            8154 |              47832 |
| graphbench | clean__interpose_selective_t384_256 |               0 |               12322 |                 0 |      5150 |                0 |               0 |            8154 |              47442 |
| gups       | clean__interpose_selective_t256_64  |               0 |                  28 |                 0 |         1 |                0 |               0 |            8194 |               4096 |
| gups       | clean__interpose_selective_t384_256 |               0 |                  14 |                 0 |         1 |                0 |               0 |            8194 |               4096 |
| redis      | clean__interpose_selective_t256_64  |               0 |                  61 |                 0 |        39 |                0 |               0 |            3454 |               1598 |
| redis      | clean__interpose_selective_t384_256 |               0 |                  76 |                 0 |        39 |                0 |               0 |            3454 |               1595 |

## Absolute baseline (clean__never)

| case       | metric                      |     median |   n |
|:-----------|:----------------------------|-----------:|----:|
| fleetbench | huge_MiB                    |    194     |   3 |
| gapbs      | gapbs_bfs_trial_s           |      0.185 |   3 |
| gapbs      | gapbs_cc_trial_s            |      0.394 |   3 |
| gapbs      | gapbs_pr_trial_s            |      5.958 |   3 |
| gapbs      | huge_MiB                    |      0     |   3 |
| graphbench | graphbench_algoreas_epoch_s |      1.072 |   3 |
| graphbench | graphbench_quotes_epoch_s   |      4.901 |   3 |
| graphbench | huge_MiB                    |      0     |   3 |
| gups       | gups_GUPS                   |      0.014 |   3 |
| gups       | gups_update_s               |     78.972 |   3 |
| gups       | huge_MiB                    |      0     |   3 |
| redis      | huge_MiB                    |      0     |   3 |
| redis      | redis_GET_p99_ms            |      0.391 |   3 |
| redis      | redis_GET_rps               | 101348     |   3 |
| redis      | redis_LPUSH_p99_ms          |      0.815 |   3 |
| redis      | redis_LPUSH_rps             | 104811     |   3 |
| redis      | redis_LRANGE_100_p99_ms     |      0.751 |   3 |
| redis      | redis_LRANGE_100_rps        |  33843.2   |   3 |
| redis      | redis_SET_p99_ms            |      0.399 |   3 |
| redis      | redis_SET_rps               | 101276     |   3 |
| redis      | redis_fork_ms               |     39.34  |   3 |
| redis      | redis_rss_MiB               |   3151.48  |   3 |
