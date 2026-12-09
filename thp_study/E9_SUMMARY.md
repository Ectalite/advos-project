# E9 - THP configurations on the external benchmarks (E9_eager, kernel of the runs: 6.17.0-bpf-fault+)

Runs: 180 ok.
Values are `median(config) / median(clean__never)` over repetitions; `huge_MiB` is the absolute
median peak AnonHugePages. Time-like metrics: < 1 is faster. `_rps` / `GUPS`: > 1 is better.
Reference runs taken from `results/E8_bpf_fault` (same kernel): clean__never, clean__always, clean__interpose_selective, clean__interpose_bpf, frag__never, frag__always__always, frag__interpose_selective, frag__interpose_bpf; shown with the prefix `E8:` except the baseline.

## gups

| config                           |   gups_GUPS |   gups_update_s |   huge_MiB |
|:---------------------------------|------------:|----------------:|-----------:|
| clean__never                     |       1     |           1     |          0 |
| E8:clean__always                 |       1.512 |           0.661 |       8190 |
| E8:clean__interpose_bpf          |       1.463 |           0.684 |       8192 |
| E8:clean__interpose_selective    |       1.512 |           0.661 |       8192 |
| E8:frag__always__always          |       1.082 |           0.925 |       2234 |
| E8:frag__interpose_bpf           |       1.273 |           0.786 |       6216 |
| E8:frag__interpose_selective     |       1.459 |           0.686 |       7684 |
| E8:frag__never                   |       0.993 |           1.007 |          0 |
| clean__interpose_bpf_eager       |       1.466 |           0.682 |       8194 |
| clean__interpose_selective_eager |       1.439 |           0.695 |       8040 |
| frag__interpose_bpf_eager        |       1.028 |           0.973 |       1250 |
| frag__interpose_selective_eager  |       1.195 |           0.837 |       4810 |

## gapbs

| config                           |   gapbs_bfs_trial_s |   gapbs_cc_trial_s |   gapbs_pr_trial_s |   huge_MiB |
|:---------------------------------|--------------------:|-------------------:|-------------------:|-----------:|
| clean__never                     |               1     |              1     |              1     |          0 |
| E8:clean__always                 |               0.917 |              0.769 |              0.676 |       4500 |
| E8:clean__interpose_bpf          |               1.192 |              0.955 |              0.67  |       4506 |
| E8:clean__interpose_selective    |               2.025 |              1.232 |              0.714 |       4506 |
| E8:frag__always__always          |               0.92  |              0.751 |              0.668 |       4500 |
| E8:frag__interpose_bpf           |               1.197 |              0.898 |              0.675 |       4506 |
| E8:frag__interpose_selective     |               2.054 |              1.189 |              0.71  |       4496 |
| E8:frag__never                   |               1.034 |              1     |              1.1   |          0 |
| clean__interpose_bpf_eager       |               1.205 |              0.962 |              0.694 |       4510 |
| clean__interpose_selective_eager |               1.223 |              0.948 |              0.679 |       3566 |
| frag__interpose_bpf_eager        |               1.195 |              0.945 |              0.679 |       4510 |
| frag__interpose_selective_eager  |               1.266 |              0.962 |              0.674 |       1460 |

## redis

| config                           |   redis_GET_p99_ms |   redis_GET_rps |   redis_LPUSH_p99_ms |   redis_LPUSH_rps |   redis_LRANGE_100_p99_ms |   redis_LRANGE_100_rps |   redis_SET_p99_ms |   redis_SET_rps |   redis_fork_ms |   redis_rss_MiB |   huge_MiB |
|:---------------------------------|-------------------:|----------------:|---------------------:|------------------:|--------------------------:|-----------------------:|-------------------:|----------------:|----------------:|----------------:|-----------:|
| clean__never                     |              1     |           1     |                1     |             1     |                     1     |                  1     |              1     |           1     |           1     |           1     |          0 |
| E8:clean__always                 |              1.069 |           0.981 |                1.352 |             0.972 |                     0.856 |                  1.009 |              0.857 |           1.005 |           0.144 |           1.005 |       3152 |
| E8:clean__interpose_bpf          |              1.035 |           0.986 |                2.023 |             0.927 |                     0.688 |                  0.96  |              0.885 |           0.995 |           0.144 |           1.002 |       3120 |
| E8:clean__interpose_selective    |              1.035 |           0.992 |                2.023 |             0.933 |                     1.096 |                  1.014 |              0.971 |           1.013 |           0.151 |           1.002 |       3128 |
| E8:frag__always__always          |              1     |           0.983 |                1.99  |             0.963 |                     0.968 |                  1.022 |              1.459 |           1.002 |           0.892 |           1.003 |       1184 |
| E8:frag__interpose_bpf           |              1     |           0.996 |                2.497 |             0.973 |                     0.672 |                  0.998 |              0.857 |           1.01  |           0.27  |           1.002 |       2980 |
| E8:frag__interpose_selective     |              1.312 |           0.965 |                2.695 |             0.928 |                     0.704 |                  1.008 |              1.057 |           0.975 |           0.229 |           1.001 |       3002 |
| E8:frag__never                   |              1     |           0.996 |                0.362 |             1.015 |                     0.76  |                  0.979 |              0.857 |           1.02  |           1.269 |           1     |          0 |
| clean__interpose_bpf_eager       |              1.035 |           0.997 |                1.847 |             0.966 |                     1.04  |                  1.006 |              0.857 |           1.012 |           0.178 |           1.004 |       3136 |
| clean__interpose_selective_eager |              1.035 |           0.998 |                1.088 |             0.991 |                     0.616 |                  0.991 |              1.029 |           1.013 |           0.817 |           1.001 |        612 |
| frag__interpose_bpf_eager        |              1     |           0.988 |                2.265 |             0.966 |                     0.736 |                  1.008 |              1     |           1.013 |           0.298 |           1.003 |       2966 |
| frag__interpose_selective_eager  |              1.035 |           0.997 |                0.538 |             0.981 |                     0.688 |                  0.99  |              0.914 |           1.007 |           1.055 |           1.002 |        490 |

## graphbench

| config                           |   graphbench_algoreas_epoch_s |   graphbench_quotes_epoch_s |   huge_MiB |
|:---------------------------------|------------------------------:|----------------------------:|-----------:|
| clean__never                     |                         1     |                       1     |          0 |
| E8:clean__always                 |                         0.997 |                       0.631 |       7264 |
| E8:clean__interpose_bpf          |                         5.873 |                       1.344 |       4170 |
| E8:clean__interpose_selective    |                        18.272 |                       5.208 |       7552 |
| E8:frag__always__always          |                         1.074 |                       0.845 |       2872 |
| E8:frag__interpose_bpf           |                         6.015 |                       1.352 |       3768 |
| E8:frag__interpose_selective     |                        18.503 |                       4.953 |       5292 |
| E8:frag__never                   |                         1.083 |                       0.993 |          0 |
| clean__interpose_bpf_eager       |                         5.941 |                       1.354 |       3788 |
| clean__interpose_selective_eager |                         9.989 |                       2.557 |       6902 |
| frag__interpose_bpf_eager        |                         5.937 |                       1.367 |       3608 |
| frag__interpose_selective_eager  |                        10.135 |                       2.494 |       6990 |

## fleetbench (geomean cpu_time ratio per suite; < 1 is faster)

| config                           |   compression |   hashing |   libc |   proto |   rpc |   simd |   stl |   swissmap |   tcmalloc |   ALL |
|:---------------------------------|--------------:|----------:|-------:|--------:|------:|-------:|------:|-----------:|-----------:|------:|
| clean__never                     |         1     |     1     |  1     |   1     | 1     |  1     | 1     |      1     |      1     | 1     |
| E8:clean__always                 |         0.991 |     0.823 |  0.793 |   0.97  | 0.843 |  1.009 | 0.853 |      0.76  |      0.8   | 0.878 |
| E8:clean__interpose_bpf          |         1.004 |     0.984 |  0.822 |   1.038 | 0.86  |  0.992 | 0.996 |      0.879 |      1.005 | 0.938 |
| E8:clean__interpose_selective    |         1.003 |     0.962 |  0.826 |   0.984 | 0.843 |  0.992 | 0.997 |      0.873 |      0.983 | 0.931 |
| E8:frag__always__always          |         1.006 |     0.828 |  0.788 |   0.953 | 0.863 |  1.026 | 0.851 |      1.026 |      0.801 | 0.895 |
| E8:frag__interpose_bpf           |         0.995 |     1.011 |  0.82  |   1.01  | 0.866 |  1.068 | 1.004 |      0.881 |      0.962 | 0.948 |
| E8:frag__interpose_selective     |         0.992 |     0.989 |  0.815 |   0.99  | 0.863 |  1.038 | 1.003 |      0.858 |      0.933 | 0.935 |
| E8:frag__never                   |         0.991 |     0.97  |  0.95  |   1.011 | 0.871 |  1.064 | 0.997 |      1.006 |      0.926 | 0.98  |
| clean__interpose_bpf_eager       |         0.995 |     0.997 |  0.826 |   0.967 | 0.978 |  1.008 | 1.01  |      0.888 |      0.971 | 0.944 |
| clean__interpose_selective_eager |         0.991 |     0.955 |  0.825 |   0.967 | 0.854 |  0.976 | 0.999 |      0.861 |      0.974 | 0.924 |
| frag__interpose_bpf_eager        |         0.992 |     0.987 |  0.807 |   1.026 | 0.844 |  1.025 | 0.993 |      0.858 |      0.95  | 0.931 |
| frag__interpose_selective_eager  |         0.991 |     0.984 |  0.81  |   0.981 | 0.862 |  1.032 | 0.996 |      0.854 |      0.955 | 0.931 |

## TLB, page faults and memory per case

`dTLB miss %` = (load + store misses) / (loads + stores), user space, whole process; `dTLB misses` and `page faults` are ratios vs clean__never (< 1: fewer); `RSS MiB` = median peak resident set of the largest measured process; `huge MiB` = median peak AnonHugePages. Summed over the case's processes (gapbs bfs/pr/cc, fleetbench suites, graphbench models).

### gups

| config                           |   RSS MiB |   huge MiB |
|:---------------------------------|----------:|-----------:|
| clean__never                     |   8193.05 |          0 |
| E8:clean__always                 |   8193.05 |       8190 |
| E8:clean__interpose_bpf          |   8198.43 |       8192 |
| E8:clean__interpose_selective    |   8195.13 |       8192 |
| E8:frag__always__always          |   8193.05 |       2234 |
| E8:frag__interpose_bpf           |   8198.44 |       6216 |
| E8:frag__interpose_selective     |   8195.12 |       7684 |
| E8:frag__never                   |   8193.05 |          0 |
| clean__interpose_bpf_eager       |   8200.43 |       8194 |
| clean__interpose_selective_eager |   8197.12 |       8040 |
| frag__interpose_bpf_eager        |   8198.44 |       1250 |
| frag__interpose_selective_eager  |   8197.12 |       4810 |

### gapbs

| config                           |   RSS MiB |   huge MiB |
|:---------------------------------|----------:|-----------:|
| clean__never                     |   4511.16 |          0 |
| E8:clean__always                 |   4511.16 |       4500 |
| E8:clean__interpose_bpf          |   4515.7  |       4506 |
| E8:clean__interpose_selective    |   4512.1  |       4506 |
| E8:frag__always__always          |   4511.1  |       4500 |
| E8:frag__interpose_bpf           |   4515.7  |       4506 |
| E8:frag__interpose_selective     |   4512.12 |       4496 |
| E8:frag__never                   |   4511.12 |          0 |
| clean__interpose_bpf_eager       |   4518.91 |       4510 |
| clean__interpose_selective_eager |   4515.28 |       3566 |
| frag__interpose_bpf_eager        |   4518.86 |       4510 |
| frag__interpose_selective_eager  |   4514.16 |       1460 |

### redis

| config                           |   RSS MiB |   huge MiB |
|:---------------------------------|----------:|-----------:|
| clean__never                     |   3183.37 |          0 |
| E8:clean__always                 |   3200.89 |       3152 |
| E8:clean__interpose_bpf          |   3191.61 |       3120 |
| E8:clean__interpose_selective    |   3189.4  |       3128 |
| E8:frag__always__always          |   3195.35 |       1184 |
| E8:frag__interpose_bpf           |   3190.96 |       2980 |
| E8:frag__interpose_selective     |   3187.94 |       3002 |
| E8:frag__never                   |   3182.85 |          0 |
| clean__interpose_bpf_eager       |   3198.6  |       3136 |
| clean__interpose_selective_eager |   3186.66 |        612 |
| frag__interpose_bpf_eager        |   3194.6  |       2966 |
| frag__interpose_selective_eager  |   3187.86 |        490 |

### graphbench

| config                           |   RSS MiB |   huge MiB |
|:---------------------------------|----------:|-----------:|
| clean__never                     |   7755.16 |          0 |
| E8:clean__always                 |   7768.4  |       7264 |
| E8:clean__interpose_bpf          |   7758.27 |       4170 |
| E8:clean__interpose_selective    |   8075.8  |       7552 |
| E8:frag__always__always          |   7849.94 |       2872 |
| E8:frag__interpose_bpf           |   7895.9  |       3768 |
| E8:frag__interpose_selective     |   7957.96 |       5292 |
| E8:frag__never                   |   5697.74 |          0 |
| clean__interpose_bpf_eager       |   7788.26 |       3788 |
| clean__interpose_selective_eager |   8070.65 |       6902 |
| frag__interpose_bpf_eager        |   8011.05 |       3608 |
| frag__interpose_selective_eager  |   7786.82 |       6990 |

### fleetbench

| config                           |   RSS MiB |   huge MiB |
|:---------------------------------|----------:|-----------:|
| clean__never                     |   2588.97 |        194 |
| E8:clean__always                 |   2578.31 |       2568 |
| E8:clean__interpose_bpf          |   2595.02 |       2504 |
| E8:clean__interpose_selective    |   2591.25 |       2504 |
| E8:frag__always__always          |   2578.17 |       2568 |
| E8:frag__interpose_bpf           |   2576.23 |       2156 |
| E8:frag__interpose_selective     |   2589.87 |       2504 |
| E8:frag__never                   |   2589    |        194 |
| clean__interpose_bpf_eager       |   2596.26 |       2506 |
| clean__interpose_selective_eager |   2573.47 |       2404 |
| frag__interpose_bpf_eager        |   2597.77 |       2506 |
| frag__interpose_selective_eager  |   2592.66 |       2470 |

## Interposer counters (absolute medians per run, summed over the case's processes)

| case       | config                           |   bpf_published |   collapse_backoffs |   create_failures |   created |   failed_regions |   mremap_merges |   peak_live_MiB |   promoted_regions |
|:-----------|:---------------------------------|----------------:|--------------------:|------------------:|----------:|-----------------:|----------------:|----------------:|-------------------:|
| fleetbench | E8:clean__interpose_bpf          |            1460 |                   3 |                 0 |        13 |                0 |               0 |            4096 |               1460 |
| fleetbench | E8:clean__interpose_selective    |               0 |                  22 |                 0 |        12 |                0 |               0 |            4096 |               1444 |
| fleetbench | E8:frag__interpose_bpf           |            1464 |                   5 |                 0 |        13 |              349 |               0 |            4096 |               1115 |
| fleetbench | E8:frag__interpose_selective     |               0 |                  19 |                 0 |        12 |               63 |               0 |            4096 |               1403 |
| fleetbench | clean__interpose_bpf_eager       |            1530 |                   1 |                 0 |        13 |                0 |               0 |            4096 |               1530 |
| fleetbench | clean__interpose_selective_eager |               0 |                   7 |                 0 |        13 |              561 |               0 |            4096 |               1066 |
| fleetbench | frag__interpose_bpf_eager        |            2038 |                   4 |                 0 |        13 |               61 |               0 |            5120 |               1977 |
| fleetbench | frag__interpose_selective_eager  |               0 |                   6 |                 0 |        12 |              684 |               0 |            4096 |               1183 |
| gapbs      | E8:clean__interpose_bpf          |            8230 |                   6 |                 0 |        55 |                0 |               0 |            4518 |               8224 |
| gapbs      | E8:clean__interpose_selective    |               0 |                 133 |                 0 |        55 |                6 |               0 |            4518 |               8224 |
| gapbs      | E8:frag__interpose_bpf           |            8203 |                  14 |                 0 |        55 |               24 |               0 |            4518 |               8175 |
| gapbs      | E8:frag__interpose_selective     |               0 |                 109 |                 0 |        55 |               19 |               0 |            4518 |               8211 |
| gapbs      | clean__interpose_bpf_eager       |            8245 |                  11 |                 0 |        55 |                1 |               0 |            4518 |               8243 |
| gapbs      | clean__interpose_selective_eager |               0 |                  51 |                 0 |        55 |             4208 |               0 |            4518 |               4037 |
| gapbs      | frag__interpose_bpf_eager        |            8232 |                  24 |                 0 |        55 |               20 |               0 |            4518 |               8122 |
| gapbs      | frag__interpose_selective_eager  |               0 |                  80 |                 0 |        55 |             5490 |               0 |            4518 |               2755 |
| graphbench | E8:clean__interpose_bpf          |           47399 |                1268 |                 0 |      5150 |               44 |               0 |            8154 |              21096 |
| graphbench | E8:clean__interpose_selective    |               0 |                8540 |                 0 |      5150 |              288 |               0 |            8154 |              47154 |
| graphbench | E8:frag__interpose_bpf           |           47402 |                1042 |                 0 |      5150 |              104 |               0 |            8154 |              19379 |
| graphbench | E8:frag__interpose_selective     |               0 |               10591 |                 0 |      5150 |            12248 |               0 |            8154 |              35194 |
| graphbench | clean__interpose_bpf_eager       |           48029 |                1601 |                 0 |      5150 |              296 |               0 |            8154 |              20526 |
| graphbench | clean__interpose_selective_eager |               0 |                2394 |                 0 |      5150 |              261 |               0 |            8154 |              47779 |
| graphbench | frag__interpose_bpf_eager        |           48029 |                1440 |                 0 |      5150 |              320 |               0 |            8154 |              19540 |
| graphbench | frag__interpose_selective_eager  |               0 |                2113 |                 0 |      5150 |              309 |               0 |            8154 |              47731 |
| gups       | E8:clean__interpose_bpf          |            4096 |                   1 |                 0 |         1 |                0 |               0 |            8194 |               4096 |
| gups       | E8:clean__interpose_selective    |               0 |                  48 |                 0 |         1 |                0 |               0 |            8194 |               4096 |
| gups       | E8:frag__interpose_bpf           |            4096 |                   1 |                 0 |         1 |              988 |               0 |            8194 |               3108 |
| gups       | E8:frag__interpose_selective     |               0 |                  25 |                 0 |         1 |              254 |               0 |            8194 |               3842 |
| gups       | clean__interpose_bpf_eager       |            4097 |                   0 |                 0 |         1 |                0 |               0 |            8194 |               4097 |
| gups       | clean__interpose_selective_eager |               0 |                   0 |                 0 |         1 |              114 |               0 |            8194 |               3983 |
| gups       | frag__interpose_bpf_eager        |            4097 |                  10 |                 0 |         1 |             3472 |               0 |            8194 |                625 |
| gups       | frag__interpose_selective_eager  |               0 |                   2 |                 0 |         1 |             1692 |               0 |            8194 |               2405 |
| redis      | E8:clean__interpose_bpf          |            1595 |                  96 |                 0 |        39 |                3 |               0 |            3454 |               1592 |
| redis      | E8:clean__interpose_selective    |               0 |                 327 |                 0 |        39 |                8 |               0 |            3454 |               1586 |
| redis      | E8:frag__interpose_bpf           |            1595 |                 107 |                 0 |        39 |               78 |               0 |            3454 |               1518 |
| redis      | E8:frag__interpose_selective     |               0 |                 362 |                 0 |        39 |               73 |               0 |            3454 |               1523 |
| redis      | clean__interpose_bpf_eager       |            1599 |                 116 |                 0 |        39 |               14 |               0 |            3454 |               1585 |
| redis      | clean__interpose_selective_eager |               0 |                  34 |                 0 |        39 |             1453 |               0 |            3454 |                146 |
| redis      | frag__interpose_bpf_eager        |            1598 |                 109 |                 0 |        39 |               95 |               0 |            3454 |               1503 |
| redis      | frag__interpose_selective_eager  |               0 |                  42 |                 0 |        39 |             1422 |               0 |            3454 |                177 |

## Absolute baseline (clean__never)

| case       | metric                      |     median |   n |
|:-----------|:----------------------------|-----------:|----:|
| fleetbench | huge_MiB                    |    194     |   3 |
| gapbs      | gapbs_bfs_trial_s           |      0.182 |   3 |
| gapbs      | gapbs_cc_trial_s            |      0.384 |   3 |
| gapbs      | gapbs_pr_trial_s            |      5.838 |   3 |
| gapbs      | huge_MiB                    |      0     |   3 |
| graphbench | graphbench_algoreas_epoch_s |      1.041 |   3 |
| graphbench | graphbench_quotes_epoch_s   |      4.503 |   3 |
| graphbench | huge_MiB                    |      0     |   3 |
| gups       | gups_GUPS                   |      0.014 |   3 |
| gups       | gups_update_s               |     75.867 |   3 |
| gups       | huge_MiB                    |      0     |   3 |
| redis      | huge_MiB                    |      0     |   3 |
| redis      | redis_GET_p99_ms            |      0.231 |   3 |
| redis      | redis_GET_rps               | 132573     |   3 |
| redis      | redis_LPUSH_p99_ms          |      0.727 |   3 |
| redis      | redis_LPUSH_rps             | 131251     |   3 |
| redis      | redis_LRANGE_100_p99_ms     |      0.999 |   3 |
| redis      | redis_LRANGE_100_rps        |  35478.6   |   3 |
| redis      | redis_SET_p99_ms            |      0.279 |   3 |
| redis      | redis_SET_rps               | 132170     |   3 |
| redis      | redis_fork_ms               |     39.572 |   3 |
| redis      | redis_rss_MiB               |   3151.38  |   3 |
