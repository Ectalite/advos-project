# Running external benchmarks with the userfaultfd handler

The project's handler (`thp_container` + `thp_handler`, policy `selective`) normally runs inside the
project's own workloads. For unmodified programs (GUPS, GAPBS, Redis, fleetbench, PyTorch...) it is
injected with an **LD_PRELOAD interposer**, `build/interpose/libthp_interpose.so`. Every large allocation
then gets its own container and handler:

- `malloc` family calls of at least 4 MiB;
- private anonymous read-write `mmap` calls of at least 4 MiB;
- PROT_NONE reservations of at least 64 MiB that the program later `mprotect`s, as tcmalloc does.

First touches go through userfaultfd, and dense 2 MiB regions are promoted with `MADV_COLLAPSE`, exactly as
in the project's workloads.

All paths below are relative to the repository root.

## 1. One-time setup

```bash
make -C src/interpose all test          # -> build/interpose/libthp_interpose.so, interpose_test
sudo sysctl vm.unprivileged_userfaultfd=1
echo madvise | sudo tee /sys/kernel/mm/transparent_hugepage/enabled
```

- **`vm.unprivileged_userfaultfd=1`:** the interposer's container also catches *kernel-mode* faults
  (for example `read()` into a fresh buffer), which an unprivileged userfaultfd only receives with this
  sysctl.
- **`enabled=madvise`:** the handler sets `MADV_HUGEPAGE` itself on the regions it promotes. With
  `always`, the kernel would fault huge pages in before the handler sees anything.

Check that it works (the output must end with `ALL OK`):

```bash
THP_INTERPOSE_POLICY=selective build/interpose/interpose_test
```

## 2. Run one program by hand

```bash
LD_PRELOAD=$PWD/build/interpose/libthp_interpose.so \
THP_INTERPOSE_POLICY=selective \
THP_INTERPOSE_STATS=/tmp/myrun \
  taskset -c 4-11 ~/benchmarks/gapbs/pr -f ~/benchmarks/gapbs/graphs/kron25.sg -n 4
```

At exit each process writes `/tmp/myrun.<pid>`, a JSON summary. Check these fields first:

| field | meaning |
|---|---|
| `created` | containers created (0 = nothing was routed: the program is static, or its allocations are below the minimum size) |
| `promoted_regions` / `failed_regions` | 2 MiB regions collapsed / whose collapse failed |
| `create_failures`, `ejected` | containers that could not be made / were given back as plain memory (`mremap`, partial `munmap`) |
| `reservations_adopted` | tcmalloc-style reservations turned into containers |
| `foreign_malloc` | 1 if the program's own allocator (e.g. static tcmalloc) overrides `malloc` |

To see the actual coverage while the program runs: `grep AnonHugePages /proc/<pid>/smaps_rollup`.

### Main settings (environment)

| variable | default | effect |
|---|---|---|
| `THP_INTERPOSE_POLICY` | `selective` | `selective`, or `selective_reclaim` (also gives back cold / zero huge pages) |
| `THP_DENSITY_THRESHOLD_PAGES` | 384 | promote a 2 MiB region once this many of its 512 pages are touched |
| `THP_RUN_THRESHOLD_PAGES` | 256 | ... or once it has a contiguous run of this many touched pages |
| `THP_INTERPOSE_MIN_BYTES` | 4194304 | smallest allocation routed to a container |
| `THP_INTERPOSE_MAX_CONTAINERS` | 1024 | above this, allocations pass through untouched |
| `THP_INTERPOSE_RESERVE_MIN_BYTES` | 67108864 | smallest PROT_NONE reservation adopted (0 = never) |
| `THP_COLLAPSE_RETRIES` / `THP_INTERPOSE_COLLAPSE_BACKOFF_US` | 1 / 1000 | `MADV_COLLAPSE` retries, and the pause after an EAGAIN (needed on 6.17) |
| `THP_INTERPOSE_DISABLE=1` | - | load the library but pass everything through (overhead check) |

**No policy (promote everything):** set `THP_DENSITY_THRESHOLD_PAGES=1 THP_RUN_THRESHOLD_PAGES=1`. Every
region is then promoted at its first fault (experiment E9).

**With Google TCMalloc** as the program's allocator, put TCMalloc first:
`LD_PRELOAD="$HOME/benchmarks/tcmalloc/libtcmalloc.so $PWD/build/interpose/libthp_interpose.so"`.
The interposer then adopts TCMalloc's reservations (`reservations_adopted` > 0).

## 3. Run the study's benchmarks with the harness

`thp_study/run_external.py` runs the five cases (`gups`, `gapbs`, `redis`, `fleetbench`, `graphbench`).
For each run it:

- sets and restores the host THP settings, and `vm.unprivileged_userfaultfd`;
- fragments memory first for the `frag__*` configurations;
- records performance, `AnonHugePages`, RSS, dTLB / page-fault counters and the interposer stats.

It needs `sudo -n` for the host settings.

```bash
# the handler set (clean + fragmented memory, selective + selective_reclaim): 60 runs, ~4 h
E6_SET=interpose python3 thp_study/run_external.py
# only some configurations and/or cases (names are OR-ed)
E6_SET=interpose python3 thp_study/run_external.py clean__interpose_selective gapbs
# summary tables -> thp_study/E6_SUMMARY.md, thp_study/data/E6_*.csv
../.venv-thp/bin/python thp_study/summarize_e6.py
```

| `E6_SET` | configurations |
|---|---|
| `kernel` (default) | kernel THP settings only (never, always, madvise ± opt-in, mTHP, defrag on fragmented memory) |
| `interpose` | `{clean,frag}__interpose_{selective,selective_reclaim}` |
| `all` | both |
| `bpf617` | E8: kernel baselines + selective + its bpf_fault port (needs the 6.17 bpf_fault kernel and `CAP_BPF`/`CAP_PERFMON`) |
| `eager617` | E9: selective / bpf with no policy (thresholds = 1) |
| `alloc617` | E10: glibc vs TCMalloc × never / always / madvise / selective, on GUPS and GAPBS |
| `threads617` | E11: GAPBS with 1 / 2 / 4 / 8 threads × never / always / selective |

How the harness behaves:

- **Output location:** results go to `thp_study/results/$E6_EXP/` (default `E6_external`), one directory
  per `config__case__rN` with a `DONE.json`. `E6_EXP` also names the summary (`E8_bpf_fault` →
  `E8_SUMMARY.md`).
- **Resume and re-run:** runs that already have a `DONE.json` are skipped, so an interrupted set can
  simply be restarted. To re-run a run, move its directory away.
- **Live progress:** `thp_study/PROGRESS.md`.
- **Exclusive use:** don't run anything else heavy and don't change THP settings by hand while a set is
  running. The harness owns the host settings.

## 4. Limitations

- **Statically linked programs:** LD_PRELOAD cannot reach them. GUPS therefore uses its dynamic build
  `bench_gups_st_dyn`.
- **Forked children:** they pass everything through, because the handler threads don't exist in the
  child. Redis's BGSAVE child is one example.
- **`selective_reclaim`:** samples only one container per process, the first of at least 64 MiB.
- **Allocation-heavy programs:** a program that keeps allocating and freeing large blocks pays for a
  container plus handler per block. That made the handler 1.6–36× slower on some E6 cases (REPORT.md,
  finding 9).
- **`bpf` policy:** it lives in a separate library (`build/interpose/libthp_interpose_bpf.so`, built by
  `make -C src/interpose/bpf`). It only works on the bpf_fault kernel; see BPF_FAULT_INSTALL_NOTES.md.
