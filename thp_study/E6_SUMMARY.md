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

## TLB, page faults and memory per case

`dTLB miss %` = (load + store misses) / (loads + stores), user space, whole process; `dTLB misses` and `page faults` are ratios vs clean__never (< 1: fewer); `RSS MiB` = median peak resident set of the largest measured process; `huge MiB` = median peak AnonHugePages. Summed over the case's processes (gapbs bfs/pr/cc, fleetbench suites, graphbench models).

### gups

| config                             |   dTLB miss % |   dTLB misses (ratio) |   RSS MiB |   huge MiB |
|:-----------------------------------|--------------:|----------------------:|----------:|-----------:|
| clean__never                       |        33.306 |                 1     |   8192.93 |          0 |
| clean__always                      |        29.135 |                 0.875 |   8192.94 |       8190 |
| clean__always_zeropage1            |        27.084 |                 0.813 |   8192.93 |       8190 |
| clean__interpose_selective         |        25.947 |                 0.779 |   8195.12 |       8192 |
| clean__interpose_selective_reclaim |        25.196 |                 0.823 |   8195.13 |       8192 |
| clean__madvise                     |        33.306 |                 1     |   8192.94 |          0 |
| clean__madvise_optin               |        28.13  |                 0.844 |   8192.91 |       8190 |
| clean__mthp1024k                   |        33.305 |                 1     |   8192.93 |          0 |
| clean__mthp128k                    |        33.306 |                 1     |   8192.94 |          0 |
| clean__mthp16k                     |        33.304 |                 1     |   8192.96 |          0 |
| clean__mthp256k                    |        33.305 |                 1     |   8192.93 |          0 |
| clean__mthp32k                     |        33.306 |                 1     |   8192.98 |          0 |
| clean__mthp512k                    |        33.305 |                 1     |   8192.93 |          0 |
| clean__mthp64k                     |        33.305 |                 1     |   8193    |          0 |
| frag__always__always               |        33.252 |                 0.998 |   8192.94 |        222 |
| frag__always__defer                |        33.305 |                 1     |   8192.6  |          8 |
| frag__always__defer+madvise        |        33.253 |                 0.999 |   8192.56 |        106 |
| frag__always__defer__khfast        |        30.416 |                 0.913 |   8192.59 |       5148 |
| frag__always__madvise              |        33.306 |                 1     |   8192.94 |          0 |
| frag__always__never                |        33.306 |                 1     |   8192.94 |          0 |
| frag__always__never__khfast        |        32.195 |                 0.967 |   8192.94 |       1876 |
| frag__interpose_selective          |        26.806 |                 0.805 |   8195.12 |       6298 |
| frag__interpose_selective_reclaim  |        24.099 |                 0.778 |   8195.12 |       6980 |
| frag__madvise_optin__always        |        28.536 |                 0.857 |   8192.91 |       6426 |
| frag__madvise_optin__defer         |        33.306 |                 1     |   8192.59 |          6 |
| frag__madvise_optin__defer+madvise |        30.386 |                 0.913 |   8192.91 |       5000 |
| frag__madvise_optin__madvise       |        29.869 |                 0.897 |   8192.91 |       5130 |
| frag__madvise_optin__never         |        33.305 |                 1     |   8192.91 |          0 |
| frag__never                        |        33.306 |                 1.001 |   8192.94 |          0 |

### gapbs

| config                             |   dTLB miss % |   dTLB misses (ratio) |   page faults (ratio) |   RSS MiB |   huge MiB |
|:-----------------------------------|--------------:|----------------------:|----------------------:|----------:|-----------:|
| clean__never                       |        31.578 |                 1     |                 1     |   4511.1  |          0 |
| clean__always                      |        16.646 |                 0.527 |                 0.012 |   4511.08 |       4500 |
| clean__always_zeropage1            |        22.656 |                 0.717 |                 0.016 |   4511.09 |       4500 |
| clean__interpose_selective         |        12.871 |                 0.412 |                 0.994 |   4512.06 |       4504 |
| clean__interpose_selective_reclaim |         4.49  |                 0.144 |                 1.019 |   4512.15 |       4504 |
| clean__madvise                     |        31.594 |                 1     |                 1     |   4511.07 |          0 |
| clean__madvise_optin               |        21.448 |                 0.679 |                 0.009 |   4511.12 |       4500 |
| clean__mthp1024k                   |        31.571 |                 1     |                 0.012 |   4511.09 |          0 |
| clean__mthp128k                    |        31.593 |                 1     |                 0.032 |   4511.16 |          0 |
| clean__mthp16k                     |        31.587 |                 1     |                 0.25  |   4511.12 |          0 |
| clean__mthp256k                    |        31.588 |                 1     |                 0.018 |   4511.13 |          0 |
| clean__mthp32k                     |        31.59  |                 1     |                 0.125 |   4511.15 |          0 |
| clean__mthp512k                    |        31.579 |                 1     |                 0.012 |   4511.13 |          0 |
| clean__mthp64k                     |        31.583 |                 1     |                 0.063 |   4511.16 |          0 |
| frag__always__always               |        11.567 |                 0.366 |                 0.221 |   4511.09 |        352 |
| frag__always__defer                |        22.657 |                 0.718 |                 0.474 |   4510.21 |        194 |
| frag__always__defer+madvise        |        24.466 |                 0.775 |                 0.606 |   4509.68 |       2840 |
| frag__always__defer__khfast        |        22.102 |                 0.7   |                 0.531 |   4509.81 |        258 |
| frag__always__madvise              |        31.583 |                 1     |                 1     |   4511.1  |          0 |
| frag__always__never                |        31.551 |                 0.999 |                 0.995 |   4511.1  |          2 |
| frag__always__never__khfast        |        31.54  |                 0.999 |                 0.969 |   4511.13 |         16 |
| frag__interpose_selective          |         7.632 |                 0.244 |                 0.996 |   4512.1  |       4370 |
| frag__interpose_selective_reclaim  |         6.331 |                 0.203 |                 1.02  |   4512.16 |       4006 |
| frag__madvise_optin__always        |        13.282 |                 0.421 |                 0.009 |   4511.12 |       4500 |
| frag__madvise_optin__defer         |        31.544 |                 0.999 |                 0.939 |   4509.53 |         64 |
| frag__madvise_optin__defer+madvise |        14.789 |                 0.468 |                 0.106 |   4511.12 |       4124 |
| frag__madvise_optin__madvise       |        17.505 |                 0.554 |                 0.125 |   4511.13 |       3866 |
| frag__madvise_optin__never         |        31.587 |                 1     |                 0.999 |   4511.09 |          0 |
| frag__never                        |        31.594 |                 1     |                 1     |   4511.12 |          0 |

### redis

| config                             |   dTLB miss % |   dTLB misses (ratio) |   page faults (ratio) |   RSS MiB |   huge MiB |
|:-----------------------------------|--------------:|----------------------:|----------------------:|----------:|-----------:|
| clean__never                       |         0.105 |                 1     |                 1     |   3182.84 |          0 |
| clean__always                      |         0.073 |                 0.704 |                 0.039 |   3202.17 |       3148 |
| clean__always_redis_default_optout |         0.107 |                 1.024 |                 1.01  |   3184.87 |          6 |
| clean__always_zeropage1            |         0.07  |                 0.668 |                 0.087 |   3192.27 |       3030 |
| clean__interpose_selective         |         0.106 |                 1.097 |                 0.576 |   3187.98 |       3120 |
| clean__interpose_selective_reclaim |         0.103 |                 1.063 |                 0.611 |   3179.8  |       3038 |
| clean__madvise                     |         0.109 |                 1.042 |                 1.008 |   3182.48 |          0 |
| clean__madvise_optin               |         0.061 |                 0.583 |                 0.028 |   3202.24 |       3152 |
| clean__mthp1024k                   |         0.101 |                 0.97  |                 0.089 |   3188.71 |          0 |
| clean__mthp128k                    |         0.112 |                 1.071 |                 0.113 |   3185.42 |          0 |
| clean__mthp16k                     |         0.111 |                 1.055 |                 0.31  |   3185.21 |          0 |
| clean__mthp256k                    |         0.104 |                 1.007 |                 0.099 |   3186.23 |          0 |
| clean__mthp32k                     |         0.111 |                 1.062 |                 0.199 |   3185.72 |          0 |
| clean__mthp512k                    |         0.109 |                 1.062 |                 0.092 |   3186.86 |          0 |
| clean__mthp64k                     |         0.102 |                 0.985 |                 0.142 |   3185.7  |          0 |
| frag__always__always               |         0.103 |                 0.987 |                 0.925 |   3185    |        230 |
| frag__always__defer                |         0.117 |                 1.117 |                 1.007 |   3176.82 |         14 |
| frag__always__defer+madvise        |         0.107 |                 1.023 |                 0.988 |   3182.39 |         70 |
| frag__always__defer__khfast        |         0.096 |                 0.923 |                 0.975 |   3179.02 |       3150 |
| frag__always__madvise              |         0.11  |                 1.052 |                 0.991 |   3182.62 |          4 |
| frag__always__never                |         0.115 |                 1.098 |                 0.989 |   3182.8  |          2 |
| frag__always__never__khfast        |         0.107 |                 1.023 |                 0.998 |   3182.63 |          2 |
| frag__interpose_selective          |         0.102 |                 1.053 |                 0.614 |   3157.82 |       2956 |
| frag__interpose_selective_reclaim  |         0.101 |                 1.043 |                 0.641 |   3179.68 |       2874 |
| frag__madvise_optin__always        |         0.068 |                 0.655 |                 0.079 |   3198.89 |       2998 |
| frag__madvise_optin__defer         |         0.106 |                 1.012 |                 0.994 |   3176.72 |         44 |
| frag__madvise_optin__defer+madvise |         0.07  |                 0.667 |                 0.489 |   3192.25 |       1840 |
| frag__madvise_optin__madvise       |         0.074 |                 0.706 |                 0.061 |   3198.42 |       3104 |
| frag__madvise_optin__never         |         0.103 |                 0.99  |                 0.981 |   3182.57 |          8 |
| frag__never                        |         0.115 |                 1.103 |                 0.991 |   3183.2  |          0 |

### graphbench

| config                             |   dTLB miss % |   dTLB misses (ratio) |   page faults (ratio) |   RSS MiB |   huge MiB |
|:-----------------------------------|--------------:|----------------------:|----------------------:|----------:|-----------:|
| clean__never                       |         0.155 |                 1     |                 1     |   7751.82 |          0 |
| clean__always                      |         0.054 |                 0.35  |                 0.048 |   7764.67 |       7250 |
| clean__always_zeropage1            |         0.059 |                 0.381 |                 0.048 |   7764.12 |       7246 |
| clean__interpose_selective         |         0.222 |                 1.581 |                 1.308 |   8054.53 |       6438 |
| clean__interpose_selective_reclaim |         0.247 |                 1.768 |                 1.308 |   8078.74 |       6250 |
| clean__madvise                     |         0.151 |                 0.971 |                 1     |   7751.85 |          0 |
| clean__madvise_optin               |         0.075 |                 0.481 |                 0.03  |   7755.62 |       7424 |
| clean__mthp1024k                   |         0.065 |                 0.422 |                 0.047 |   3640.72 |          0 |
| clean__mthp128k                    |         0.069 |                 0.446 |                 0.051 |   7755.83 |          0 |
| clean__mthp16k                     |         0.106 |                 0.68  |                 0.253 |   7752.65 |          0 |
| clean__mthp256k                    |         0.066 |                 0.428 |                 0.04  |   7944.7  |          0 |
| clean__mthp32k                     |         0.087 |                 0.562 |                 0.13  |   8082.04 |          0 |
| clean__mthp512k                    |         0.066 |                 0.426 |                 0.038 |   7758.19 |          0 |
| clean__mthp64k                     |         0.075 |                 0.486 |                 0.073 |   7755.89 |          0 |
| frag__always__always               |         0.152 |                 0.98  |                 1     |   7751.4  |         94 |
| frag__always__defer                |         0.154 |                 0.991 |                 1.004 |   7764.53 |         68 |
| frag__always__defer+madvise        |         0.154 |                 0.996 |                 1.003 |   7655.44 |        302 |
| frag__always__defer__khfast        |         0.134 |                 0.863 |                 0.963 |   7655.67 |       3280 |
| frag__always__madvise              |         0.155 |                 1.002 |                 1     |   3639.8  |          2 |
| frag__always__never                |         0.154 |                 0.994 |                 1     |   7751.45 |          2 |
| frag__always__never__khfast        |         0.157 |                 1.012 |                 1     |   7751.68 |          0 |
| frag__interpose_selective          |         0.226 |                 1.605 |                 1.308 |   8046.14 |       5568 |
| frag__interpose_selective_reclaim  |         0.248 |                 1.78  |                 1.309 |   8075.87 |       6092 |
| frag__madvise_optin__always        |         0.078 |                 0.5   |                 0.06  |   8038.61 |       7472 |
| frag__madvise_optin__defer         |         0.162 |                 1.043 |                 0.997 |   7752.21 |        250 |
| frag__madvise_optin__defer+madvise |         0.077 |                 0.497 |                 0.044 |   7956.67 |       7410 |
| frag__madvise_optin__madvise       |         0.074 |                 0.48  |                 0.032 |   7777.58 |       7336 |
| frag__madvise_optin__never         |         0.165 |                 1.064 |                 1     |   7752.04 |          2 |
| frag__never                        |         0.153 |                 0.987 |                 1     |   7751.53 |          0 |

### fleetbench

| config                             |   dTLB miss % |   dTLB misses (ratio) |   page faults (ratio) |   RSS MiB |   huge MiB |
|:-----------------------------------|--------------:|----------------------:|----------------------:|----------:|-----------:|
| clean__never                       |         0.465 |                 1     |                 1     |   2589.09 |        194 |
| clean__always                      |         0.191 |                 0.417 |                 0.008 |   2577.95 |       2568 |
| clean__always_zeropage1            |         0.118 |                 0.257 |                 0.008 |   2578.03 |       2568 |
| clean__interpose_selective         |         0.337 |                 0.744 |                 0.555 |   2572.25 |       2462 |
| clean__interpose_selective_reclaim |         0.316 |                 0.679 |                 0.56  |   2572.05 |       2462 |
| clean__madvise                     |         0.456 |                 0.993 |                 1     |   2588.53 |        194 |
| clean__madvise_optin               |         0.465 |                 0.991 |                 0.997 |   2588.72 |        194 |
| clean__mthp1024k                   |         0.447 |                 0.965 |                 0.009 |   2575.17 |        204 |
| clean__mthp128k                    |         0.446 |                 0.971 |                 0.035 |   2569.18 |        198 |
| clean__mthp16k                     |         0.457 |                 0.985 |                 0.253 |   2567.97 |        196 |
| clean__mthp256k                    |         0.446 |                 0.97  |                 0.02  |   2570.42 |        198 |
| clean__mthp32k                     |         0.462 |                 0.979 |                 0.128 |   2568.43 |        196 |
| clean__mthp512k                    |         0.459 |                 0.981 |                 0.012 |   2572.2  |        198 |
| clean__mthp64k                     |         0.457 |                 0.984 |                 0.066 |   2568.88 |        198 |
| frag__always__always               |         0.263 |                 0.576 |                 0.268 |   2577.05 |       1890 |
| frag__always__defer                |         0.403 |                 0.873 |                 0.84  |   2578.03 |        370 |
| frag__always__defer+madvise        |         0.369 |                 0.805 |                 0.792 |   2594.7  |        380 |
| frag__always__defer__khfast        |         0.355 |                 0.771 |                 0.768 |   2593.16 |       1350 |
| frag__always__madvise              |         0.405 |                 0.885 |                 0.866 |   2592.76 |        262 |
| frag__always__never                |         0.365 |                 0.798 |                 0.881 |   2595.13 |        256 |
| frag__always__never__khfast        |         0.34  |                 0.746 |                 0.775 |   2591.21 |        908 |
| frag__interpose_selective          |         0.303 |                 0.651 |                 0.57  |   2572    |       2336 |
| frag__interpose_selective_reclaim  |         0.313 |                 0.667 |                 0.535 |   2572.16 |       2462 |
| frag__madvise_optin__always        |         0.466 |                 0.992 |                 0.995 |   2589.04 |        194 |
| frag__madvise_optin__defer         |         0.475 |                 1.01  |                 0.988 |   2568.2  |        196 |
| frag__madvise_optin__defer+madvise |         0.471 |                 1.002 |                 0.995 |   2589.43 |        194 |
| frag__madvise_optin__madvise       |         0.467 |                 0.992 |                 0.997 |   2588.97 |        194 |
| frag__madvise_optin__never         |         0.476 |                 1.015 |                 0.995 |   2588.73 |        194 |
| frag__never                        |         0.476 |                 1.007 |                 0.999 |   2588.6  |        194 |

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
