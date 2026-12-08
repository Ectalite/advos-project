# E6 - THP configurations on the external benchmarks (E6_external, kernel of the runs: 6.8.0-149-generic)

Runs: 438 ok.
Values are `median(config) / median(clean__never)` over repetitions; `huge_MiB` is the absolute
median peak AnonHugePages. Time-like metrics: < 1 is faster. `_rps` / `GUPS`: > 1 is better.

## gups

| config                             |   gups_GUPS |   gups_update_s |   huge_MiB |
|:-----------------------------------|------------:|----------------:|-----------:|
| clean__never                       |       1     |           1     |          0 |
| clean__always                      |       1.443 |           0.693 |       8190 |
| clean__always_zeropage1            |       1.569 |           0.637 |       8190 |
| clean__interpose_selective         |       1.624 |           0.616 |       8192 |
| clean__interpose_selective_reclaim |       1.123 |           0.89  |       8192 |
| clean__madvise                     |       0.999 |           1.001 |          0 |
| clean__madvise_optin               |       1.487 |           0.673 |       8190 |
| clean__mthp1024k                   |       1.051 |           0.952 |          0 |
| clean__mthp128k                    |       0.949 |           1.053 |          0 |
| clean__mthp16k                     |       1.038 |           0.964 |          0 |
| clean__mthp256k                    |       0.988 |           1.013 |          0 |
| clean__mthp32k                     |       1.018 |           0.982 |          0 |
| clean__mthp512k                    |       1.022 |           0.979 |          0 |
| clean__mthp64k                     |       1.031 |           0.97  |          0 |
| frag__always__always               |       1.008 |           0.992 |        222 |
| frag__always__defer                |       0.895 |           1.117 |          8 |
| frag__always__defer+madvise        |       0.923 |           1.083 |        106 |
| frag__always__defer__khfast        |       1.242 |           0.805 |       5148 |
| frag__always__madvise              |       0.945 |           1.059 |          0 |
| frag__always__never                |       0.861 |           1.16  |          0 |
| frag__always__never__khfast        |       1.008 |           0.992 |       1876 |
| frag__interpose_selective          |       1.516 |           0.66  |       6298 |
| frag__interpose_selective_reclaim  |       1.145 |           0.873 |       6980 |
| frag__madvise_optin__always        |       1.432 |           0.699 |       6426 |
| frag__madvise_optin__defer         |       0.814 |           1.229 |          6 |
| frag__madvise_optin__defer+madvise |       1.251 |           0.8   |       5000 |
| frag__madvise_optin__madvise       |       1.3   |           0.769 |       5130 |
| frag__madvise_optin__never         |       0.981 |           1.019 |          0 |
| frag__never                        |       0.901 |           1.109 |          0 |

## gapbs

| config                             |   gapbs_bfs_trial_s |   gapbs_cc_trial_s |   gapbs_pr_trial_s |   huge_MiB |
|:-----------------------------------|--------------------:|-------------------:|-------------------:|-----------:|
| clean__never                       |               1     |              1     |              1     |          0 |
| clean__always                      |               0.933 |              0.821 |              0.645 |       4500 |
| clean__always_zeropage1            |               0.944 |              0.829 |              0.704 |       4500 |
| clean__interpose_selective         |               3.175 |              1.601 |              0.72  |       4504 |
| clean__interpose_selective_reclaim |               3.181 |              1.58  |              0.694 |       4504 |
| clean__madvise                     |               1.002 |              1.013 |              1.018 |          0 |
| clean__madvise_optin               |               0.93  |              0.802 |              0.678 |       4500 |
| clean__mthp1024k                   |               0.963 |              0.958 |              0.973 |          0 |
| clean__mthp128k                    |               0.979 |              0.994 |              1.138 |          0 |
| clean__mthp16k                     |               0.986 |              0.991 |              1.118 |          0 |
| clean__mthp256k                    |               0.976 |              0.974 |              1.119 |          0 |
| clean__mthp32k                     |               0.979 |              0.994 |              1.162 |          0 |
| clean__mthp512k                    |               0.971 |              0.972 |              1.001 |          0 |
| clean__mthp64k                     |               0.971 |              0.978 |              1.107 |          0 |
| frag__always__always               |               1.028 |              0.812 |              0.616 |        352 |
| frag__always__defer                |               1.035 |              0.813 |              0.808 |        194 |
| frag__always__defer+madvise        |               1.035 |              0.848 |              0.733 |       2840 |
| frag__always__defer__khfast        |               1.084 |              0.794 |              0.679 |        258 |
| frag__always__madvise              |               1.032 |              1.007 |              1.123 |          0 |
| frag__always__never                |               1.025 |              0.974 |              1.15  |          2 |
| frag__always__never__khfast        |               1.047 |              0.967 |              1.085 |         16 |
| frag__interpose_selective          |               3.224 |              1.569 |              0.705 |       4370 |
| frag__interpose_selective_reclaim  |               3.216 |              1.581 |              0.707 |       4006 |
| frag__madvise_optin__always        |               0.926 |              0.81  |              0.624 |       4500 |
| frag__madvise_optin__defer         |               1.04  |              1.051 |              1.316 |         64 |
| frag__madvise_optin__defer+madvise |               0.934 |              0.772 |              0.63  |       4124 |
| frag__madvise_optin__madvise       |               0.923 |              0.791 |              0.647 |       3866 |
| frag__madvise_optin__never         |               1.044 |              1.017 |              1.083 |          0 |
| frag__never                        |               1.021 |              1.013 |              1.18  |          0 |

## redis

| config                             |   redis_GET_p99_ms |   redis_GET_rps |   redis_LPUSH_p99_ms |   redis_LPUSH_rps |   redis_LRANGE_100_p99_ms |   redis_LRANGE_100_rps |   redis_SET_p99_ms |   redis_SET_rps |   redis_fork_ms |   redis_rss_MiB |   huge_MiB |
|:-----------------------------------|-------------------:|----------------:|---------------------:|------------------:|--------------------------:|-----------------------:|-------------------:|----------------:|----------------:|----------------:|-----------:|
| clean__never                       |              1     |           1     |                1     |             1     |                     1     |                  1     |              1     |           1     |           1     |           1     |          0 |
| clean__always                      |              0.891 |           1.081 |                1.901 |             1.035 |                     0.957 |                  1.018 |              0.933 |           1.029 |           0.168 |           1.005 |       3148 |
| clean__always_redis_default_optout |              0.913 |           1.065 |                0.99  |             1.027 |                     2.065 |                  1.017 |              0.978 |           1.018 |           0.98  |           1.001 |          6 |
| clean__always_zeropage1            |              0.913 |           1.071 |                1.841 |             1.024 |                     1.011 |                  1.001 |              0.955 |           1.039 |           0.207 |           1.002 |       3030 |
| clean__interpose_selective         |              0.913 |           1.081 |                2.632 |             0.636 |                     0.915 |                  1.039 |              1.602 |           1.003 |           0.184 |           1.001 |       3120 |
| clean__interpose_selective_reclaim |              0.913 |           1.069 |                2.392 |             0.607 |                     1.447 |                  1.028 |              1.602 |           0.991 |           0.213 |           1.001 |       3038 |
| clean__madvise                     |              1.022 |           1.067 |                0.99  |             1.016 |                     0.979 |                  1.005 |              1.045 |           1.003 |           1.054 |           1     |          0 |
| clean__madvise_optin               |              0.913 |           1.069 |                1.751 |             1.038 |                     0.957 |                  1.003 |              0.955 |           1.037 |           0.159 |           1.005 |       3152 |
| clean__mthp1024k                   |              1.065 |           0.977 |                1.29  |             1.026 |                     0.979 |                  1.004 |              0.978 |           1.03  |           0.892 |           1.001 |          0 |
| clean__mthp128k                    |              0.913 |           1.074 |                0.94  |             1.053 |                     0.989 |                  1.021 |              0.978 |           1.029 |           0.911 |           1     |          0 |
| clean__mthp16k                     |              1.087 |           1.074 |                0.99  |             1.032 |                     0.957 |                  1.004 |              0.978 |           1.031 |           0.929 |           1     |          0 |
| clean__mthp256k                    |              1.022 |           1.068 |                1     |             1.047 |                     0.957 |                  1.017 |              1     |           1.032 |           0.917 |           1     |          0 |
| clean__mthp32k                     |              0.935 |           1.05  |                1     |             1.033 |                     0.957 |                  0.993 |              0.978 |           1.046 |           0.932 |           1     |          0 |
| clean__mthp512k                    |              0.913 |           1.071 |                1.13  |             1.034 |                     0.989 |                  1.012 |              1     |           1.038 |           0.922 |           1.001 |          0 |
| clean__mthp64k                     |              1.065 |           1.069 |                0.94  |             1.051 |                     1.032 |                  1.022 |              1     |           1.041 |           0.92  |           1     |          0 |
| frag__always__always               |              0.913 |           1.082 |                1.07  |             1.049 |                     0.989 |                  1.025 |              1     |           1.033 |           1.217 |           1.001 |        230 |
| frag__always__defer                |              0.913 |           1.059 |                0.65  |             1.044 |                     0.989 |                  1.009 |              1     |           1.017 |           1.433 |           0.998 |         14 |
| frag__always__defer+madvise        |              0.956 |           1.044 |                0.599 |             1.034 |                     0.979 |                  0.984 |              0.955 |           1.026 |           1.246 |           1     |         70 |
| frag__always__defer__khfast        |              0.956 |           1.039 |                0.62  |             1.039 |                     2.055 |                  1.001 |              1.022 |           0.939 |           0.082 |           1.002 |       3150 |
| frag__always__madvise              |              0.913 |           1.073 |                0.449 |             1.059 |                     0.979 |                  1.01  |              0.933 |           1.035 |           1.238 |           1     |          4 |
| frag__always__never                |              0.956 |           1.074 |                0.469 |             1.061 |                     0.968 |                  1.015 |              1.022 |           1.005 |           1.226 |           1     |          2 |
| frag__always__never__khfast        |              0.913 |           1.075 |                0.469 |             1.06  |                     0.989 |                  0.998 |              0.955 |           1.04  |           1.233 |           1     |          2 |
| frag__interpose_selective          |              1.022 |           1.072 |                2.872 |             0.615 |                     0.957 |                  1.003 |              1.602 |           0.909 |           0.24  |           1.001 |       2956 |
| frag__interpose_selective_reclaim  |              0.956 |           1.069 |                2.722 |             0.624 |                     1.458 |                  1.011 |              1.579 |           0.938 |           0.237 |           1.001 |       2874 |
| frag__madvise_optin__always        |              0.913 |           1.075 |                1.831 |             1.024 |                     1.011 |                  1.019 |              1.022 |           1.038 |           0.204 |           1.004 |       2998 |
| frag__madvise_optin__defer         |              1.305 |           1.012 |                0.65  |             0.953 |                     0.979 |                  1.021 |              1.089 |           0.907 |           1.398 |           0.998 |         44 |
| frag__madvise_optin__defer+madvise |              0.913 |           1.064 |                0.519 |             1.046 |                     0.968 |                  1.007 |              0.955 |           1.029 |           0.574 |           1.004 |       1840 |
| frag__madvise_optin__madvise       |              0.935 |           1.072 |                1.831 |             1.021 |                     0.957 |                  1.006 |              0.955 |           1.035 |           0.185 |           1.004 |       3104 |
| frag__madvise_optin__never         |              1.022 |           0.991 |                0.479 |             1.026 |                     1     |                  1.003 |              0.978 |           1.014 |           1.207 |           1     |          8 |
| frag__never                        |              0.913 |           1.065 |                0.459 |             1.049 |                     0.979 |                  1.011 |              0.955 |           1.029 |           1.237 |           1     |          0 |

## graphbench

| config                             |   graphbench_algoreas_epoch_s |   graphbench_quotes_epoch_s |   huge_MiB |
|:-----------------------------------|------------------------------:|----------------------------:|-----------:|
| clean__never                       |                         1     |                       1     |          0 |
| clean__always                      |                         0.994 |                       0.688 |       7250 |
| clean__always_zeropage1            |                         1.008 |                       0.715 |       7246 |
| clean__interpose_selective         |                        29.376 |                       8.425 |       6438 |
| clean__interpose_selective_reclaim |                        36.077 |                      10.017 |       6250 |
| clean__madvise                     |                         0.987 |                       1.02  |          0 |
| clean__madvise_optin               |                         0.962 |                       0.662 |       7424 |
| clean__mthp1024k                   |                         1.005 |                       0.822 |          0 |
| clean__mthp128k                    |                         0.995 |                       0.804 |          0 |
| clean__mthp16k                     |                         0.993 |                       0.938 |          0 |
| clean__mthp256k                    |                         0.992 |                       0.831 |          0 |
| clean__mthp32k                     |                         1.012 |                       0.855 |          0 |
| clean__mthp512k                    |                         1.026 |                       0.788 |          0 |
| clean__mthp64k                     |                         0.995 |                       0.864 |          0 |
| frag__always__always               |                         1.005 |                       1.572 |         94 |
| frag__always__defer                |                         1.018 |                       1.183 |         68 |
| frag__always__defer+madvise        |                         1.03  |                       1.357 |        302 |
| frag__always__defer__khfast        |                         0.98  |                       1.322 |       3280 |
| frag__always__madvise              |                         1.02  |                       1.026 |          2 |
| frag__always__never                |                         1     |                       1.03  |          2 |
| frag__always__never__khfast        |                         1.089 |                       1.028 |          0 |
| frag__interpose_selective          |                        30.231 |                       8.31  |       5568 |
| frag__interpose_selective_reclaim  |                        37.218 |                       9.949 |       6092 |
| frag__madvise_optin__always        |                         0.968 |                       0.688 |       7472 |
| frag__madvise_optin__defer         |                         1.076 |                       1.064 |        250 |
| frag__madvise_optin__defer+madvise |                         0.963 |                       0.712 |       7410 |
| frag__madvise_optin__madvise       |                         0.948 |                       0.676 |       7336 |
| frag__madvise_optin__never         |                         1.151 |                       1.022 |          2 |
| frag__never                        |                         1.093 |                       1.013 |          0 |

## fleetbench (geomean cpu_time ratio per suite; < 1 is faster)

| config                             |   compression |   hashing |   libc |   proto |   rpc |   simd |   stl |   swissmap |   tcmalloc |   ALL |
|:-----------------------------------|--------------:|----------:|-------:|--------:|------:|-------:|------:|-----------:|-----------:|------:|
| clean__never                       |         1     |     1     |  1     |   1     | 1     |  1     | 1     |      1     |      1     | 1     |
| clean__always                      |         0.998 |     0.839 |  0.829 |   1.001 | 0.988 |  0.993 | 0.831 |      0.774 |      0.835 | 0.899 |
| clean__always_zeropage1            |         1.013 |     0.802 |  0.817 |   1.002 | 1.022 |  1.007 | 0.832 |      0.821 |      0.831 | 0.899 |
| clean__interpose_selective         |         0.997 |     0.957 |  0.827 |   0.978 | 0.977 |  0.979 | 0.968 |      0.89  |      0.975 | 0.933 |
| clean__interpose_selective_reclaim |         1.002 |     1.012 |  0.826 |   1.009 | 1.003 |  1.026 | 0.987 |      0.881 |      0.968 | 0.951 |
| clean__madvise                     |         1.001 |     0.955 |  0.982 |   0.989 | 0.998 |  0.977 | 0.976 |      1.005 |      1.049 | 0.986 |
| clean__madvise_optin               |         0.99  |     0.975 |  0.991 |   1.005 | 1.018 |  0.974 | 0.979 |      0.996 |      0.993 | 0.988 |
| clean__mthp1024k                   |         0.997 |     0.911 |  0.941 |   0.979 | 0.992 |  0.999 | 0.971 |      1.001 |      0.948 | 0.965 |
| clean__mthp128k                    |         0.997 |     0.919 |  0.971 |   0.991 | 1.001 |  0.971 | 0.994 |      0.992 |      0.997 | 0.974 |
| clean__mthp16k                     |         1.002 |     0.925 |  0.981 |   0.998 | 1.017 |  0.977 | 0.993 |      1.006 |      1.008 | 0.981 |
| clean__mthp256k                    |         0.994 |     0.908 |  0.965 |   1.003 | 0.986 |  0.975 | 0.974 |      0.995 |      0.985 | 0.969 |
| clean__mthp32k                     |         0.994 |     0.915 |  0.979 |   0.996 | 0.993 |  0.97  | 0.976 |      0.997 |      1.015 | 0.975 |
| clean__mthp512k                    |         1.003 |     0.922 |  0.982 |   0.995 | 1.012 |  0.997 | 0.988 |      1.002 |      1.009 | 0.984 |
| clean__mthp64k                     |         1.005 |     0.93  |  1.008 |   0.991 | 1.009 |  0.961 | 0.994 |      1.019 |      1.05  | 0.989 |
| frag__always__always               |         0.995 |     0.828 |  0.823 |   0.985 | 1.002 |  0.998 | 0.829 |      1.03  |      0.854 | 0.91  |
| frag__always__defer                |         1.006 |     0.865 |  1.004 |   0.987 | 1.002 |  0.999 | 0.871 |      1.045 |      0.944 | 0.972 |
| frag__always__defer+madvise        |         0.999 |     0.86  |  0.987 |   1.008 | 1.019 |  1.008 | 0.85  |      1.034 |      0.916 | 0.966 |
| frag__always__defer__khfast        |         0.993 |     0.85  |  0.997 |   1.007 | 1.003 |  1.001 | 0.84  |      1.047 |      0.857 | 0.961 |
| frag__always__madvise              |         0.993 |     0.858 |  0.973 |   1.015 | 1.016 |  0.999 | 0.864 |      1.044 |      0.925 | 0.962 |
| frag__always__never                |         1     |     0.837 |  0.987 |   1.03  | 1.118 |  1.002 | 0.853 |      1.031 |      0.899 | 0.966 |
| frag__always__never__khfast        |         0.991 |     0.833 |  0.976 |   1.008 | 0.987 |  0.988 | 0.825 |      1.018 |      0.83  | 0.946 |
| frag__interpose_selective          |         1.002 |     1.02  |  0.808 |   1.013 | 1.009 |  1.035 | 0.99  |      0.837 |      0.944 | 0.946 |
| frag__interpose_selective_reclaim  |         0.998 |     1.005 |  0.807 |   1.036 | 1.018 |  1.046 | 0.981 |      0.883 |      0.947 | 0.948 |
| frag__madvise_optin__always        |         0.993 |     0.994 |  0.974 |   1.01  | 1.016 |  1.055 | 0.991 |      1.022 |      1.037 | 1.003 |
| frag__madvise_optin__defer         |         0.989 |     0.995 |  0.965 |   1.026 | 1.025 |  1.053 | 0.985 |      1.039 |      1.046 | 1.002 |
| frag__madvise_optin__defer+madvise |         0.997 |     0.994 |  0.979 |   1.019 | 1.055 |  1.062 | 0.995 |      1.052 |      1.033 | 1.01  |
| frag__madvise_optin__madvise       |         0.989 |     1.014 |  0.977 |   1.01  | 1.031 |  1.062 | 0.991 |      1.005 |      1.054 | 1.007 |
| frag__madvise_optin__never         |         0.991 |     1.003 |  0.985 |   1.071 | 1.037 |  1.06  | 0.995 |      1.055 |      1.07  | 1.015 |
| frag__never                        |         1.006 |     1.011 |  0.976 |   1.029 | 1.02  |  1.074 | 0.993 |      1.042 |      1.066 | 1.015 |

## Interposer counters (absolute medians per run, summed over the case's processes)

| case       | config                             |   bpf_published |   collapse_backoffs |   create_failures |   created |   failed_regions |   mremap_merges |   peak_live_MiB |   promoted_regions |
|:-----------|:-----------------------------------|----------------:|--------------------:|------------------:|----------:|-----------------:|----------------:|----------------:|-------------------:|
| fleetbench | clean__interpose_selective         |               0 |                   0 |                 0 |        13 |                0 |               0 |            4096 |               1473 |
| fleetbench | clean__interpose_selective_reclaim |               0 |                   0 |                 0 |        12 |                0 |               0 |            4096 |               1472 |
| fleetbench | frag__interpose_selective          |               0 |                   0 |                 0 |        13 |               63 |               0 |            4096 |               1410 |
| fleetbench | frag__interpose_selective_reclaim  |               0 |                   0 |                 0 |        12 |               12 |               0 |            4096 |               1456 |
| gapbs      | clean__interpose_selective         |               0 |                   0 |                 0 |        55 |               13 |               0 |            4518 |               8217 |
| gapbs      | clean__interpose_selective_reclaim |               0 |                   0 |                 0 |        55 |               19 |               0 |            4518 |               8211 |
| gapbs      | frag__interpose_selective          |               0 |                   0 |                 0 |        55 |              307 |               0 |            4518 |               7923 |
| gapbs      | frag__interpose_selective_reclaim  |               0 |                   0 |                 0 |        55 |              799 |               0 |            4518 |               7431 |
| graphbench | clean__interpose_selective         |               0 |                   0 |                 0 |      5150 |             6653 |               0 |            8154 |              40789 |
| graphbench | clean__interpose_selective_reclaim |               0 |                   0 |                 0 |      5150 |             5494 |               0 |            8154 |              41948 |
| graphbench | frag__interpose_selective          |               0 |                   0 |                 0 |      5150 |             8438 |               0 |            8154 |              39004 |
| graphbench | frag__interpose_selective_reclaim  |               0 |                   0 |                 0 |      5150 |             6622 |               0 |            8154 |              40820 |
| gups       | clean__interpose_selective         |               0 |                   0 |                 0 |         1 |                0 |               0 |            8194 |               4096 |
| gups       | clean__interpose_selective_reclaim |               0 |                   0 |                 0 |         1 |                0 |               0 |            8194 |               4096 |
| gups       | frag__interpose_selective          |               0 |                   0 |                 0 |         1 |              947 |               0 |            8194 |               3149 |
| gups       | frag__interpose_selective_reclaim  |               0 |                   0 |                 0 |         1 |              604 |               0 |            8194 |               3492 |
| redis      | clean__interpose_selective         |               0 |                   0 |                 0 |        39 |                2 |               0 |            3454 |               1592 |
| redis      | clean__interpose_selective_reclaim |               0 |                   0 |                 0 |        39 |                2 |               0 |            3454 |               1592 |
| redis      | frag__interpose_selective          |               0 |                   0 |                 0 |        39 |               85 |               0 |            3454 |               1510 |
| redis      | frag__interpose_selective_reclaim  |               0 |                   0 |                 0 |        39 |              108 |               0 |            3454 |               1486 |

## Absolute baseline (clean__never)

| case       | metric                      |     median |   n |
|:-----------|:----------------------------|-----------:|----:|
| fleetbench | huge_MiB                    |    194     |   3 |
| gapbs      | gapbs_bfs_trial_s           |      0.183 |   3 |
| gapbs      | gapbs_cc_trial_s            |      0.388 |   3 |
| gapbs      | gapbs_pr_trial_s            |      6.347 |   3 |
| gapbs      | huge_MiB                    |      0     |   3 |
| graphbench | graphbench_algoreas_epoch_s |      1.065 |   3 |
| graphbench | graphbench_quotes_epoch_s   |      4.673 |   3 |
| graphbench | huge_MiB                    |      0     |   3 |
| gups       | gups_GUPS                   |      0.013 |   3 |
| gups       | gups_update_s               |     82.657 |   3 |
| gups       | huge_MiB                    |      0     |   3 |
| redis      | huge_MiB                    |      0     |   3 |
| redis      | redis_GET_p99_ms            |      0.367 |   3 |
| redis      | redis_GET_rps               | 117509     |   3 |
| redis      | redis_LPUSH_p99_ms          |      0.799 |   3 |
| redis      | redis_LPUSH_rps             | 117911     |   3 |
| redis      | redis_LRANGE_100_p99_ms     |      0.751 |   3 |
| redis      | redis_LRANGE_100_rps        |  35144.4   |   3 |
| redis      | redis_SET_p99_ms            |      0.359 |   3 |
| redis      | redis_SET_rps               | 122324     |   3 |
| redis      | redis_fork_ms               |     37     |   3 |
| redis      | redis_rss_MiB               |   3151.42  |   3 |
