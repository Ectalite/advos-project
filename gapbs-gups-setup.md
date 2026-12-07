# GAPBS and GUPS: install and run

GAPBS and GUPS are **reference workloads** (see the benchmark analysis): GUPS measures the largest gain huge pages can bring, and GAPBS is a simple, scalable graph workload. Run everything on the Linux test machine. The THP settings and the measurement commands are the same as in [graphbench-workload.md](graphbench-workload.md), sections 4–5.

## 0. Prerequisites (Debian/Ubuntu)

```bash
sudo apt install build-essential git libnuma-dev linux-tools-common linux-tools-$(uname -r)
```

Write down the commit of each repository we build (`git rev-parse HEAD`), so that the results can be reproduced.

---

## 1. GAPBS

### Build

```bash
git clone https://github.com/sbeamer/gapbs
cd gapbs
make
make test          # optional sanity check
```

This builds one binary per algorithm: `bfs`, `pr`, `cc`, `bc`, `sssp`, `tc`, plus a `converter` tool.

### Run

`-g N` generates a Kronecker graph with 2^N vertices, and `-u N` a uniform random graph. `-n` is the number of trials. GAPBS uses OpenMP, so we set the number of threads with `OMP_NUM_THREADS`:

```bash
OMP_NUM_THREADS=16 ./bfs -g 20 -n 1      # quick test, 2^20 vertices
OMP_NUM_THREADS=16 ./pr  -g 24 -n 5
OMP_NUM_THREADS=16 ./cc  -g 24 -n 5
```

Use `./bfs -h` for all flags.

**Choosing the size.** Memory use roughly doubles with each step of `-g`. Start at `-g 22` and increase it until the peak memory use (`/usr/bin/time -v` → "Maximum resident set size") reaches about half of the machine's RAM. Then do the THP comparison at 3–4 sizes in that range, to see from which working-set size huge pages start to help.

**Avoid regenerating the graph on every run.** Graph generation is part of every run unless we save the graph once. Save it in GAPBS's binary format (check the exact flags with `./converter -h`):

```bash
./converter -g 25 -b kron25.sg
OMP_NUM_THREADS=16 ./pr -f kron25.sg -n 5
```

**What to record:** the per-trial times printed by GAPBS (ignore the first trial), together with the `perf stat` and `/proc/vmstat` counters from the GraphBench guide.

Kernels to use: **`bfs`**, **`pr`** and **`cc`**. They cover short traversals and repeated passes over the whole graph. `bc`, `sssp` and `tc` are optional.

---

## 2. GUPS (from vmitosis-workloads)

We use the GUPS version from the vMitosis paper's workloads, so that we use the same code as earlier work on page tables.

### Build

```bash
git clone https://github.com/mitosis-project/vmitosis-workloads
cd vmitosis-workloads
mkdir -p bin                 # the Makefile does not create it
make gups
```

This builds `bin/bench_gups_st`, a single-threaded version. The build links statically (`-static`) against `libnuma`, `librt`, `libpthread` and `libm`. If linking fails, check that the static libraries (`libnuma.a`, etc.) are installed.

### Run

The only argument is the **table size in GiB**, rounded down to a power of two. Without an argument the default is **64 GiB**, which is too big for the 32 GiB machine, so always pass a size:

```bash
rm -f /tmp/alloctest-bench.ready
./bin/bench_gups_st 16       # 16 GiB table, 2^30 random updates
```

The number of updates is fixed at compile time (`NUPDATE` in `gups/gups.c`, default 2^30).

**Measuring only the update phase.** The program first fills the table, then creates `/tmp/alloctest-bench.ready`, then does the random updates. To leave the fill phase out of the measurement, start `perf` when that file appears:

```bash
rm -f /tmp/alloctest-bench.ready
./bin/bench_gups_st 16 &
PID=$!
while [ ! -e /tmp/alloctest-bench.ready ]; do sleep 0.1; done
perf stat -e dTLB-load-misses,dTLB-store-misses,page-faults -p $PID
```

`perf stat -p` stops when the process exits. Its "seconds time elapsed" is the update time, and the result is **GUPS = 2^30 / time / 10^9**.

> I did not check `common/main-st.c`, the file that provides `main()`. If it already prints a time or a GUPS rate, use that number instead.

### GUPS and the `madvise` THP setting

GUPS allocates its table with a plain `malloc` and never calls `madvise`. So with `enabled=madvise` it behaves exactly like `never`. To test the "the application asks for huge pages" case, recent glibc versions (2.35+) can make `malloc` request huge pages on its own:

```bash
GLIBC_TUNABLES=glibc.malloc.hugetlb=1 ./bin/bench_gups_st 16
```

Check that it worked with `grep AnonHugePages /proc/$PID/smaps_rollup` while the program runs.

---

## 3. Suggested experiment matrix

| workload | sizes | THP configs | repetitions |
|---|---|---|---|
| GAPBS `bfs`, `pr`, `cc` | 3–4 values of `-g` | A–D (see GraphBench guide) | 5, report the median |
| GUPS | 4, 8, 16 GiB | A–D | 5, report the median |

Run each configuration on a clean machine (drop caches and compact memory first). Then run it again after fragmenting memory, for example by filling the page cache with a large file read, so that the `defrag` and `khugepaged` settings actually have an effect.
