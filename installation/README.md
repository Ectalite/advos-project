# THP study: installing and running the benchmarks

This folder installs everything the THP study needs and runs its experiments:
- the external benchmarks (Redis, fleetbench, GAPBS, GUPS, GraphBench);
- Google TCMalloc as a shared library;
- the THP project's own workloads and interposer;
- the two extra kernels: Linux 6.17 with bpf_fault, and mainline Linux 7.3.8.

It also keeps the pipelines that ran the study, in `scripts/pipelines/`.

The study itself lives in the project, under `CS477-Proj-THP_Benchmarking/thp_study`:
- `run_study.py` runs the project's own workloads;
- `run_external.py` runs the external benchmarks;
- `REPORT.md` has the findings.

These scripts install what that code expects and call it.

## Requirements

- **OS:** Ubuntu 24.04 (the study ran on kernel 6.8.0 in a 16-vCPU KVM guest with 31 GiB of RAM). Passwordless `sudo` is required: the harness changes `/sys/kernel/mm` settings and restores them after each run.
- **CPUs:** the harness pins work to specific CPUs, so the machine needs at least 16 of them. Workloads run on CPU 3, threaded parts on CPUs 4–11, and the Redis client on CPUs 12–15.
- **Disk space:**

  | What | Size |
  |---|---|
  | GraphBench datasets | about 73 GB with every dataset; the two the study uses are much smaller |
  | GAPBS Kronecker graph | 4.7 GB |
  | Linux 6.17 + bpf_fault tree and packages | 14 GB |
  | Linux 7.3 tree and packages | 3 GB |
  | fleetbench (bazel cache in `~/.cache/bazel`) | about 1 GB |

- **Paths:** the defaults are below. Each one can be overridden from the environment (see `scripts/lib.sh`). `run_external.py` hardcodes `~/benchmarks` and `~/gb-env`, so keep those two for the external benchmarks.

  | Variable | Default | What |
  |---|---|---|
  | `BENCH_DIR` | `~/benchmarks` | benchmark sources, builds, kernel trees |
  | `PROJECT` | `~/gregory/CS477-Proj-THP_Benchmarking` | the THP project |
  | `SWEEP` | `~/gregory/promo_threshold_sweep` | promotion-threshold sweep (E13) |
  | `THP_VENV` | `~/gregory/.venv-thp` | analysis venv (pandas, matplotlib) |
  | `GB_ENV` | `~/gb-env` | GraphBench venv (PyTorch CPU, PyG) |
  | `JOBS` | number of CPUs − 2 | build parallelism |

- **Versions:** the benchmark sources are pinned to the commits the study used (see `scripts/lib.sh`). Set `FLEETBENCH_COMMIT=""` (or the GAPBS / vMitosis equivalent) to take the latest instead.

## Layout

```
installation/
├── Makefile                 make help: every step below
├── README.md
├── files/                   files the installs copy into place
│   ├── graphbench/          gb_load.py, gb_workload.py, gb_compat.py, datasets.txt
│   └── fleetbench/          thp_tcmalloc_so/BUILD (shared TCMalloc target)
└── scripts/
    ├── lib.sh               paths, pinned versions, helpers (sourced by every script)
    ├── install/             one script per benchmark, plus deps and the project
    ├── kernel/              bpf_fault 6.17 and 7.3.8 builds, GRUB helper, QEMU test VM
    ├── run/                 run experiments by name, smoke tests, analysis
    └── pipelines/           the pipelines that ran the study (records, see below)
```

## 1. Install on the 6.8 host

```bash
cd ~/benchmarks/installation
```

```bash
make all
```

`make all` runs these steps in order. Each one can also be run on its own:

| Step | Script | What it does |
|---|---|---|
| `make deps` | `install/deps.sh` | apt packages (compilers, clang/libc++, libnuma, Redis, perf, libbpf) and bazelisk as `~/.local/bin/bazel` |
| `make redis` | `install/redis.sh` | Redis 7 from Ubuntu. The system service is disabled, because the harness starts its own server per run. |
| `make fleetbench` | `install/fleetbench.sh` | clones fleetbench and builds the 9 suites with clang (`--config=clang --config=opt --config=haswell`) |
| `make tcmalloc` | `install/tcmalloc.sh` | builds TCMalloc from fleetbench's copy as `~/benchmarks/tcmalloc/libtcmalloc.so`, to load with `LD_PRELOAD` (E10) |
| `make gapbs` | `install/gapbs.sh` | builds GAPBS and generates `graphs/kron25.sg` (2^25 vertices). `GRAPH_SCALE=22` makes a small test graph instead. |
| `make gups` | `install/gups.sh` | builds vMitosis GUPS, static, plus a dynamic `bench_gups_st_dyn` that `LD_PRELOAD` can reach |
| `make graphbench` | `install/graphbench.sh` | creates the `~/gb-env` venv (PyTorch CPU, torch_geometric, graphbench-lib) and loads the `bluesky_quotes` and `topologicalorder_easy` datasets. `DATASETS="..."` loads others (`files/graphbench/datasets.txt` lists them). |
| `make project` | `install/project.sh` | builds the project's workloads and the userfaultfd interposer, creates the analysis venv and builds the threshold sweep |
| `make test` | `run/smoke_test.sh` | one short run of every benchmark; logs go to `~/benchmarks/test_logs` |

**Before you start:** clone the project to `$PROJECT` first (and the sweep to `$SWEEP` for E13). The scripts build those repositories but do not clone them.

## 2. Run the experiments

```bash
make list
```

```bash
make run EXP='E1 E2'
```

`make list` shows every experiment, the kernel it needs and what it measures. `make run` calls `scripts/run/experiment.sh`, which works as follows:
- **Kernel check:** it refuses to run an experiment on the wrong kernel, and refuses to start while another benchmark is running.
- **Commands:** it starts `run_study.py`, `run_fragmented.py`, `run_external.py` or the sweep with the right `E6_SET` / `E6_EXP` / `STUDY_KERNEL_TAG`.
- **bpf_fault capabilities:** for experiments that use bpf_fault, it adds `CAP_BPF` and `CAP_PERFMON` as ambient capabilities.
- **Resuming:** runs that already have a `DONE.json` are skipped, so an interrupted experiment resumes.
- **Restoring the host:** host settings are journaled and restored at the end. After a crash, run `python3 thp_study/run_study.py --restore` and `make evaluation-recover` from the project.

Long experiments should run detached, so they survive the SSH session:

```bash
setsid nohup make run EXP=E6 > ~/e6.log 2>&1 < /dev/null &
```

| Kernel | Experiments | Approximate time |
|---|---|---|
| 6.8 | E1 E2 E3 E4 E5 E6 E6i E7 E13 E13c E14 E14ext | E1 1 h; E5 2 h; E6 10 h; E6i, E14ext 2–2.5 h each; E13 about 5 h |
| 6.17 bpf_fault | K617 E8 E8perf E9 E10 E10ext E11 E11ext | E8 6–7 h; the others 2–3 h each |
| 7.3.8 | K73 K73ext E12 | K73 70 min; K73ext 2.5 h |

## 3. The other kernels

Two rules for both kernels:
- **No script reboots the machine.** Each install keeps the newest 6.8 kernel as the GRUB default and boots the new kernel **once**, on the next reboot. After a second reboot the machine is back on 6.8.
- **Rebooting is up to you.** When it's acceptable, run `sudo reboot`.

### Linux 6.17 with bpf_fault (E8–E11)

```bash
make kernel-bpf
```

```bash
make kernel-bpf-install
```

- **`kernel/bpf_fault_build.sh`:** clones `github.com/bpf-fault/linux-bpf-fault` (pinned) and configures it from the running kernel's config plus `localmodconfig`, `BPF_FAULT=y` and BTF. It builds `.deb` packages (about 45 min at `-j14`) and `vmlinux`, then the project's bpf interposer (`src/interpose/bpf`, `KDIR` = this tree).
- **`kernel/bpf_fault_install.sh`:** installs the image package only, then arms it for the next boot.
- **Test before rebooting:** `make vng` builds a test-only kernel tree for virtme-ng. Then `scripts/kernel/vng.sh run <command>` runs a command in a QEMU guest on that kernel. This is how the handler was debugged before rebooting the host.
- **More detail:** the problems hit along the way and their fixes are in `thp_study/BPF_FAULT_INSTALL_NOTES.md`.

### Mainline Linux 7.3.8 (K73, K73ext, E12)

```bash
make kernel-73
```

```bash
make kernel-73-install
```

- **`kernel/linux73_build.sh`:** downloads the kernel.org tarball and checks its sha256 (and the signature, when the kernel.org keys can be fetched). It starts from the bpf_fault kernel's config, or the running one, enables THP, userfaultfd and compaction, removes debug info, and builds `7.3.8-thp73` packages (about 1 h).
- **`kernel/linux73_install.sh`:** installs the image and arms it for the next boot.

### GRUB

```bash
scripts/kernel/boot.sh list
```

- **`boot.sh list`:** shows the installed kernels and the GRUB state.
- **`boot.sh once <release>`:** arms another kernel for one boot.
- **`boot.sh default <release>`:** changes the default kernel.

## 4. Analysis

```bash
make analyse
```

```bash
make analyse EXP='E14 verdict'
```

`run/analyse.sh` regenerates every summary from the saved results with the project's scripts: `analyze.py`, `summarize_e5.py`, `summarize_e6.py` (E6, E8–E11, K73ext, E14), `compare_kernels.py`, `verdict.py`, `plot_e13.py` and `summarize_e14.py`. The output goes to:
- `thp_study/*_SUMMARY.md`, `VERDICT_5PCT.md` and `E14_COMPARISON.md`;
- `thp_study/data/` (CSV);
- `thp_study/plots/`.

## Pipelines (`scripts/pipelines/`)

These are copies of the unattended pipelines that ran the study, kept as records of exactly what ran, in order. They still use the original absolute paths (`/home/advos2026-1/...`). Most ran as transient systemd units (`systemd-run`). Two ran as boot units, whose files are in `pipelines/systemd/`: they start automatically after rebooting into the right kernel, run once, then disable themselves. To run something again, use `make run`. Progress was logged to `~/benchmarks/PIPELINE_STATUS.md`.

| Pipeline | Kernel | What it did |
|---|---|---|
| `pipeline.sh` | 6.8 | E5 (defrag on fragmented memory), analysis, GraphBench dataset download, benchmark smoke tests |
| `pipeline2.sh` | 6.8 | GraphBench datasets one per process, memory-capped (the all-at-once load needed > 26 GiB), then the smoke tests |
| `pipeline3.sh` | 6.8 | E6: external benchmarks × kernel THP configurations (378 runs), then the E6 summary |
| `pipeline4.sh` | 6.8 | E6 interposer set: rebuilds the interposer, runs its unit test, 60 runs under the userfaultfd handler |
| `pipeline5.sh` | 6.17 | boot unit `thp-pipeline5`: builds both interposers, smoke tests, K617 (E1–E4 on 6.17), E8 (userfaultfd vs bpf_fault, 150 runs) |
| `pipeline5_rerun.sh` | 6.17 | re-runs the failed E8 runs (the TCMalloc / libbpf deadlock, fixed), then regenerates the summaries |
| `pipeline6_e9.sh` | 6.17 | E9: both handlers without a policy (promote at the first fault), 60 runs |
| `pipeline7_e10_e11.sh` | 6.17 | E10 (glibc vs TCMalloc) and E11 (1–8 threads), project workloads and external benchmarks |
| `pipeline8_perf.sh` | 6.17 | E8perf: E8's clean-memory subset again with working perf counters (75 runs) |
| `pipeline9_k73_build.sh` | 6.17 | downloads, checks and builds Linux 7.3.8, installs it, arms it for one boot, enables the K73 boot unit |
| `pipeline10_k73.sh` | 7.3.8 | boot unit `thp-pipeline10-k73`: K73 (E1, E3, E4 on 7.3), K73ext (60 external runs), 7.3 vs 6.17 / 6.8 comparisons |
| `pipeline_e13c.sh` | 6.8 | E13c: EAGAIN requeue sweep (1,800 samples) and `selective_reclaim` with the new shrink rule (600 samples) |
| `pipeline_e14.sh` | 6.8 | E14: the E1 setup and the external set at thresholds 256/64 vs 384/256 (240 samples + 60 runs) |
| `test_benchmarks.sh` | any | the original smoke test (`run/smoke_test.sh` is the same with configurable paths) |

`pipeline_e13c.sh` and `pipeline_e14.sh` can still be started as they are, from the project root:

```bash
setsid nohup thp_study/pipeline_e14.sh > /dev/null 2>&1 < /dev/null &
```

## AI Notice

This folder (the scripts, the Makefile and this README) was written with an AI assistant, Claude (Anthropic), from the commands and pipelines used during the study. 