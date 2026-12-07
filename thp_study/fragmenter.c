// Physical-memory fragmenter for the E5 experiment.
//
// Fills (almost) all free memory with 4 KiB anonymous pages, then frees every
// other page with MADV_DONTNEED. The pages it keeps pin each freed hole's buddy,
// so the freed memory stays as order-0 blocks and no free 2 MiB block is left:
// a THP allocation can then succeed only by compacting (migrating) our pages.
// The anonymous pages are movable, so compaction *can* succeed; that is exactly
// what the THP `defrag` knob decides to do (direct, deferred to kcompactd, or not).
//
// Usage: fragmenter <reserve_MiB> [keep_every=2]
//   Prints "ready <held_kib> <freed_kib>" on stdout once fragmented, then sleeps
//   until SIGTERM/SIGINT.
#define _GNU_SOURCE
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

static long meminfo_kib(const char *key) {
    FILE *f = fopen("/proc/meminfo", "r");
    char line[256];
    long value = -1;
    size_t len = strlen(key);
    while (f && fgets(line, sizeof line, f))
        if (!strncmp(line, key, len) && line[len] == ':') { value = atol(line + len + 1); break; }
    if (f) fclose(f);
    return value;
}

// Free memory (KiB) sitting in blocks of order >= 9 (2 MiB), all zones.
static long free_big_kib(void) {
    FILE *f = fopen("/proc/buddyinfo", "r");
    char line[512];
    long total = 0;
    while (f && fgets(line, sizeof line, f)) {
        char *p = strstr(line, "zone");
        if (!p) continue;
        p += 4;
        while (*p == ' ') p++;
        while (*p && *p != ' ') p++;          // skip zone name
        for (int order = 0; order < 11; order++) {
            long n = strtol(p, &p, 10);
            if (order >= 9) total += n * (4L << order);
        }
    }
    if (f) fclose(f);
    return total;
}

static volatile sig_atomic_t stop;
static void on_signal(int s) { (void)s; stop = 1; }

int main(int argc, char **argv) {
    long reserve_mib = argc > 1 ? atol(argv[1]) : 256;
    long keep_every = argc > 2 ? atol(argv[2]) : 2;
    const size_t page = 4096;

    // Be the preferred OOM victim if the estimate overshoots.
    FILE *adj = fopen("/proc/self/oom_score_adj", "w");
    if (adj) { fputs("1000", adj); fclose(adj); }

    long free_kib = meminfo_kib("MemFree");
    long target_kib = free_kib - reserve_mib * 1024;
    if (target_kib <= 0) { fprintf(stderr, "not enough free memory (%ld KiB)\n", free_kib); return 1; }
    size_t bytes = (size_t)target_kib * 1024 / page * page;

    char *p = mmap(NULL, bytes, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
    if (p == MAP_FAILED) { perror("mmap"); return 1; }
    if (madvise(p, bytes, MADV_NOHUGEPAGE)) { perror("madvise(NOHUGEPAGE)"); return 1; }

    for (size_t off = 0; off < bytes; off += page) p[off] = (char)off | 1;   // 4 KiB faults, all memory

    size_t freed = 0;
    for (size_t off = 0, i = 0; off < bytes; off += page, i++)
        if (i % keep_every) { madvise(p + off, page, MADV_DONTNEED); freed += page; }

    // Phase 2: some free memory is still in >= 2 MiB blocks (never handed out above).
    // Take those blocks with THP faults. The caller sets host defrag=never first, so a
    // fault takes a free 2 MiB block if one exists and otherwise falls back to a 4 KiB
    // page; it never compacts (which would merge our holes back into free blocks).
    size_t grabbed = 0;
    for (int round = 0; round < 4; round++) {
        long big = free_big_kib();
        if (big < 32 * 1024) break;
        size_t len = (size_t)big * 1024 + (2u << 20);
        char *raw = mmap(NULL, len + (2u << 20), PROT_READ | PROT_WRITE,
                         MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
        if (raw == MAP_FAILED) break;
        char *h = (char *)(((size_t)raw + (2u << 20) - 1) & ~(size_t)((2u << 20) - 1));
        madvise(h, len, MADV_HUGEPAGE);
        for (size_t off = 0; off < len; off += 2u << 20) h[off] = 1;
        grabbed += len;
    }

    signal(SIGTERM, on_signal);
    signal(SIGINT, on_signal);
    printf("ready %zu %zu %zu %ld\n", (bytes - freed) / 1024, freed / 1024, grabbed / 1024, free_big_kib());
    fflush(stdout);
    while (!stop) pause();
    return 0;
}
