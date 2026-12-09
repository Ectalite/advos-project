# E8 - THP configurations on the external benchmarks (E8_bpf_fault, kernel of the runs: 6.17.0-bpf-fault+)

Runs: 150 ok.
Values are `median(config) / median(clean__never)` over repetitions; `huge_MiB` is the absolute
median peak AnonHugePages. Time-like metrics: < 1 is faster. `_rps` / `GUPS`: > 1 is better.

## gups

| config                       |   gups_GUPS |   gups_update_s |   huge_MiB |
|:-----------------------------|------------:|----------------:|-----------:|
| clean__never                 |       1     |           1     |          0 |
| clean__always                |       1.512 |           0.661 |       8190 |
| clean__interpose_bpf         |       1.463 |           0.684 |       8192 |
| clean__interpose_selective   |       1.512 |           0.661 |       8192 |
| clean__madvise_optin         |       1.55  |           0.645 |       8190 |
| frag__always__always         |       1.082 |           0.925 |       2234 |
| frag__interpose_bpf          |       1.273 |           0.786 |       6216 |
| frag__interpose_selective    |       1.459 |           0.686 |       7684 |
| frag__madvise_optin__madvise |       1.49  |           0.671 |       7662 |
| frag__never                  |       0.993 |           1.007 |          0 |

## gapbs

| config                       |   gapbs_bfs_trial_s |   gapbs_cc_trial_s |   gapbs_pr_trial_s |   huge_MiB |
|:-----------------------------|--------------------:|-------------------:|-------------------:|-----------:|
| clean__never                 |               1     |              1     |              1     |          0 |
| clean__always                |               0.917 |              0.769 |              0.676 |       4500 |
| clean__interpose_bpf         |               1.192 |              0.955 |              0.67  |       4506 |
| clean__interpose_selective   |               2.025 |              1.232 |              0.714 |       4506 |
| clean__madvise_optin         |               0.906 |              0.756 |              0.644 |       4500 |
| frag__always__always         |               0.92  |              0.751 |              0.668 |       4500 |
| frag__interpose_bpf          |               1.197 |              0.898 |              0.675 |       4506 |
| frag__interpose_selective    |               2.054 |              1.189 |              0.71  |       4496 |
| frag__madvise_optin__madvise |               0.899 |              0.735 |              0.673 |       4500 |
| frag__never                  |               1.034 |              1     |              1.1   |          0 |

## redis

| config                       |   redis_GET_p99_ms |   redis_GET_rps |   redis_LPUSH_p99_ms |   redis_LPUSH_rps |   redis_LRANGE_100_p99_ms |   redis_LRANGE_100_rps |   redis_SET_p99_ms |   redis_SET_rps |   redis_fork_ms |   redis_rss_MiB |   huge_MiB |
|:-----------------------------|-------------------:|----------------:|---------------------:|------------------:|--------------------------:|-----------------------:|-------------------:|----------------:|----------------:|----------------:|-----------:|
| clean__never                 |              1     |           1     |                1     |             1     |                     1     |                  1     |              1     |           1     |           1     |           1     |          0 |
| clean__always                |              1.069 |           0.981 |                1.352 |             0.972 |                     0.856 |                  1.009 |              0.857 |           1.005 |           0.144 |           1.005 |       3152 |
| clean__interpose_bpf         |              1.035 |           0.986 |                2.023 |             0.927 |                     0.688 |                  0.96  |              0.885 |           0.995 |           0.144 |           1.002 |       3120 |
| clean__interpose_selective   |              1.035 |           0.992 |                2.023 |             0.933 |                     1.096 |                  1.014 |              0.971 |           1.013 |           0.151 |           1.002 |       3128 |
| clean__madvise_optin         |              1.035 |           0.982 |                1.253 |             0.971 |                     0.976 |                  1.001 |              0.857 |           1.002 |           0.176 |           1.005 |       3132 |
| frag__always__always         |              1     |           0.983 |                1.99  |             0.963 |                     0.968 |                  1.022 |              1.459 |           1.002 |           0.892 |           1.003 |       1184 |
| frag__interpose_bpf          |              1     |           0.996 |                2.497 |             0.973 |                     0.672 |                  0.998 |              0.857 |           1.01  |           0.27  |           1.002 |       2980 |
| frag__interpose_selective    |              1.312 |           0.965 |                2.695 |             0.928 |                     0.704 |                  1.008 |              1.057 |           0.975 |           0.229 |           1.001 |       3002 |
| frag__madvise_optin__madvise |              1     |           1     |                1.891 |             0.965 |                     0.664 |                  1.016 |              0.828 |           1.018 |           0.23  |           1.005 |       3060 |
| frag__never                  |              1     |           0.996 |                0.362 |             1.015 |                     0.76  |                  0.979 |              0.857 |           1.02  |           1.269 |           1     |          0 |

## graphbench

| config                       |   graphbench_algoreas_epoch_s |   graphbench_quotes_epoch_s |   huge_MiB |
|:-----------------------------|------------------------------:|----------------------------:|-----------:|
| clean__never                 |                         1     |                       1     |          0 |
| clean__always                |                         0.997 |                       0.631 |       7264 |
| clean__interpose_bpf         |                         5.873 |                       1.344 |       4170 |
| clean__interpose_selective   |                        18.272 |                       5.208 |       7552 |
| clean__madvise_optin         |                         0.975 |                       0.635 |       7424 |
| frag__always__always         |                         1.074 |                       0.845 |       2872 |
| frag__interpose_bpf          |                         6.015 |                       1.352 |       3768 |
| frag__interpose_selective    |                        18.503 |                       4.953 |       5292 |
| frag__madvise_optin__madvise |                         0.964 |                       0.643 |       7382 |
| frag__never                  |                         1.083 |                       0.993 |          0 |

## fleetbench (geomean cpu_time ratio per suite; < 1 is faster)

| config                       |   compression |   hashing |   libc |   proto |   rpc |   simd |   stl |   swissmap |   tcmalloc |   ALL |
|:-----------------------------|--------------:|----------:|-------:|--------:|------:|-------:|------:|-----------:|-----------:|------:|
| clean__never                 |         1     |     1     |  1     |   1     | 1     |  1     | 1     |      1     |      1     | 1     |
| clean__always                |         0.991 |     0.823 |  0.793 |   0.97  | 0.843 |  1.009 | 0.853 |      0.76  |      0.8   | 0.878 |
| clean__interpose_bpf         |         1.004 |     0.984 |  0.822 |   1.038 | 0.86  |  0.992 | 0.996 |      0.879 |      1.005 | 0.938 |
| clean__interpose_selective   |         1.003 |     0.962 |  0.826 |   0.984 | 0.843 |  0.992 | 0.997 |      0.873 |      0.983 | 0.931 |
| clean__madvise_optin         |         0.992 |     1.021 |  0.997 |   0.975 | 0.852 |  0.992 | 1.03  |      1.014 |      0.978 | 0.991 |
| frag__always__always         |         1.006 |     0.828 |  0.788 |   0.953 | 0.863 |  1.026 | 0.851 |      1.026 |      0.801 | 0.895 |
| frag__interpose_bpf          |         0.995 |     1.011 |  0.82  |   1.01  | 0.866 |  1.068 | 1.004 |      0.881 |      0.962 | 0.948 |
| frag__interpose_selective    |         0.992 |     0.989 |  0.815 |   0.99  | 0.863 |  1.038 | 1.003 |      0.858 |      0.933 | 0.935 |
| frag__madvise_optin__madvise |         0.988 |     0.942 |  0.949 |   1.015 | 0.859 |  1.016 | 0.975 |      0.998 |      0.929 | 0.967 |
| frag__never                  |         0.991 |     0.97  |  0.95  |   1.011 | 0.871 |  1.064 | 0.997 |      1.006 |      0.926 | 0.98  |

## TLB, page faults and memory per case

`dTLB miss %` = (load + store misses) / (loads + stores), user space, whole process; `dTLB misses` and `page faults` are ratios vs clean__never (< 1: fewer); `RSS MiB` = median peak resident set of the largest measured process; `huge MiB` = median peak AnonHugePages. Summed over the case's processes (gapbs bfs/pr/cc, fleetbench suites, graphbench models).

### gups

| config                       |   RSS MiB |   huge MiB |
|:-----------------------------|----------:|-----------:|
| clean__never                 |   8193.05 |          0 |
| clean__always                |   8193.05 |       8190 |
| clean__interpose_bpf         |   8198.43 |       8192 |
| clean__interpose_selective   |   8195.13 |       8192 |
| clean__madvise_optin         |   8193.02 |       8190 |
| frag__always__always         |   8193.05 |       2234 |
| frag__interpose_bpf          |   8198.44 |       6216 |
| frag__interpose_selective    |   8195.12 |       7684 |
| frag__madvise_optin__madvise |   8193.02 |       7662 |
| frag__never                  |   8193.05 |          0 |

### gapbs

| config                       |   RSS MiB |   huge MiB |
|:-----------------------------|----------:|-----------:|
| clean__never                 |   4511.16 |          0 |
| clean__always                |   4511.16 |       4500 |
| clean__interpose_bpf         |   4515.7  |       4506 |
| clean__interpose_selective   |   4512.1  |       4506 |
| clean__madvise_optin         |   4511.17 |       4500 |
| frag__always__always         |   4511.1  |       4500 |
| frag__interpose_bpf          |   4515.7  |       4506 |
| frag__interpose_selective    |   4512.12 |       4496 |
| frag__madvise_optin__madvise |   4511.12 |       4500 |
| frag__never                  |   4511.12 |          0 |

### redis

| config                       |   RSS MiB |   huge MiB |
|:-----------------------------|----------:|-----------:|
| clean__never                 |   3183.37 |          0 |
| clean__always                |   3200.89 |       3152 |
| clean__interpose_bpf         |   3191.61 |       3120 |
| clean__interpose_selective   |   3189.4  |       3128 |
| clean__madvise_optin         |   3200.99 |       3132 |
| frag__always__always         |   3195.35 |       1184 |
| frag__interpose_bpf          |   3190.96 |       2980 |
| frag__interpose_selective    |   3187.94 |       3002 |
| frag__madvise_optin__madvise |   3199.13 |       3060 |
| frag__never                  |   3182.85 |          0 |

### graphbench

| config                       |   RSS MiB |   huge MiB |
|:-----------------------------|----------:|-----------:|
| clean__never                 |   7755.16 |          0 |
| clean__always                |   7768.4  |       7264 |
| clean__interpose_bpf         |   7758.27 |       4170 |
| clean__interpose_selective   |   8075.8  |       7552 |
| clean__madvise_optin         |   7758.76 |       7424 |
| frag__always__always         |   7849.94 |       2872 |
| frag__interpose_bpf          |   7895.9  |       3768 |
| frag__interpose_selective    |   7957.96 |       5292 |
| frag__madvise_optin__madvise |   7759.02 |       7382 |
| frag__never                  |   5697.74 |          0 |

### fleetbench

| config                       |   RSS MiB |   huge MiB |
|:-----------------------------|----------:|-----------:|
| clean__never                 |   2588.97 |        194 |
| clean__always                |   2578.31 |       2568 |
| clean__interpose_bpf         |   2595.02 |       2504 |
| clean__interpose_selective   |   2591.25 |       2504 |
| clean__madvise_optin         |   2589.2  |        194 |
| frag__always__always         |   2578.17 |       2568 |
| frag__interpose_bpf          |   2576.23 |       2156 |
| frag__interpose_selective    |   2589.87 |       2504 |
| frag__madvise_optin__madvise |   2589.1  |        194 |
| frag__never                  |   2589    |        194 |

## Interposer counters (absolute medians per run, summed over the case's processes)

| case       | config                     |   bpf_published |   collapse_backoffs |   create_failures |   created |   failed_regions |   mremap_merges |   peak_live_MiB |   promoted_regions |
|:-----------|:---------------------------|----------------:|--------------------:|------------------:|----------:|-----------------:|----------------:|----------------:|-------------------:|
| fleetbench | clean__interpose_bpf       |            1460 |                   3 |                 0 |        13 |                0 |               0 |            4096 |               1460 |
| fleetbench | clean__interpose_selective |               0 |                  22 |                 0 |        12 |                0 |               0 |            4096 |               1444 |
| fleetbench | frag__interpose_bpf        |            1464 |                   5 |                 0 |        13 |              349 |               0 |            4096 |               1115 |
| fleetbench | frag__interpose_selective  |               0 |                  19 |                 0 |        12 |               63 |               0 |            4096 |               1403 |
| gapbs      | clean__interpose_bpf       |            8230 |                   6 |                 0 |        55 |                0 |               0 |            4518 |               8224 |
| gapbs      | clean__interpose_selective |               0 |                 133 |                 0 |        55 |                6 |               0 |            4518 |               8224 |
| gapbs      | frag__interpose_bpf        |            8203 |                  14 |                 0 |        55 |               24 |               0 |            4518 |               8175 |
| gapbs      | frag__interpose_selective  |               0 |                 109 |                 0 |        55 |               19 |               0 |            4518 |               8211 |
| graphbench | clean__interpose_bpf       |           47399 |                1268 |                 0 |      5150 |               44 |               0 |            8154 |              21096 |
| graphbench | clean__interpose_selective |               0 |                8540 |                 0 |      5150 |              288 |               0 |            8154 |              47154 |
| graphbench | frag__interpose_bpf        |           47402 |                1042 |                 0 |      5150 |              104 |               0 |            8154 |              19379 |
| graphbench | frag__interpose_selective  |               0 |               10591 |                 0 |      5150 |            12248 |               0 |            8154 |              35194 |
| gups       | clean__interpose_bpf       |            4096 |                   1 |                 0 |         1 |                0 |               0 |            8194 |               4096 |
| gups       | clean__interpose_selective |               0 |                  48 |                 0 |         1 |                0 |               0 |            8194 |               4096 |
| gups       | frag__interpose_bpf        |            4096 |                   1 |                 0 |         1 |              988 |               0 |            8194 |               3108 |
| gups       | frag__interpose_selective  |               0 |                  25 |                 0 |         1 |              254 |               0 |            8194 |               3842 |
| redis      | clean__interpose_bpf       |            1595 |                  96 |                 0 |        39 |                3 |               0 |            3454 |               1592 |
| redis      | clean__interpose_selective |               0 |                 327 |                 0 |        39 |                8 |               0 |            3454 |               1586 |
| redis      | frag__interpose_bpf        |            1595 |                 107 |                 0 |        39 |               78 |               0 |            3454 |               1518 |
| redis      | frag__interpose_selective  |               0 |                 362 |                 0 |        39 |               73 |               0 |            3454 |               1523 |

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
