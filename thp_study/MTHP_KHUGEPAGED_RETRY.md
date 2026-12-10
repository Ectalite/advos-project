# khugepaged keeps retrying the collapse of mTHP folios it already made (Linux 7.3.8)

*Supplement to finding 16 of the THP study (E12). Measured 2026-12-09 on mainline 7.3.8 (`7.3.8-thp73`), KVM guest, Intel Xeon Platinum 8276L, 16 vCPU, 31 GiB.*

## Summary

Since Linux 7.2, khugepaged can collapse anonymous memory into mTHP sizes (16 kB–1 MiB), not only 2 MiB. When it does, the collapse is never treated as finished. On every later scan, khugepaged tries to collapse each mTHP folio it already created. Each attempt allocates a new folio, takes the process's `mmap_lock` for writing and flushes the TLB for the 2 MiB range. Only then does it see that the folio is already large enough, and it backs out.

- **Correctness:** nothing is copied and no data changes.
- **Cost:** on a 512 MiB region in 64 kB folios, about 22,000 aborted attempts per second, using about 44% of one CPU, for as long as the region exists. With 2 MiB folios khugepaged collapses once and stops.
- **Effect on our benchmarks:** dense steady-state work is up to 17% slower with 16 kB or 64 kB collapse than with no huge pages at all.

## Observation

**Setup.** khugepaged scans every 100 ms, 65,536 pages per scan. One mTHP size is set to `madvise`, 2 MiB to `never`, and `max_ptes_none=511`. A 512 MiB private anonymous region is filled with 4 KiB pages, then marked with `MADV_HUGEPAGE`. The counters are read once a second from `/sys/kernel/mm/transparent_hugepage/hugepages-<N>kB/stats/` and from `/proc/<khugepaged>/stat`.

| time | 64 kB `nr_anon` | 64 kB `collapse_alloc` (cumulative) | khugepaged CPU (cumulative) |
|---|---|---|---|
| 1 s | 8,192 | 17,221 | 0.54 s |
| 2 s | 8,192 | 40,960 | 0.98 s |
| 5 s | 8,192 | 110,592 | 2.27 s |
| 10 s | 8,192 | 225,280 | 4.39 s |
| *2 MiB instead, at 10 s* | *380 (system-wide)* | *256, after the first second* | *0.30 s, after the first second* |

- **The region is fully collapsed after the first second.** All 8,192 folios of 64 kB exist; that number never changes.
- **`collapse_alloc` keeps rising:** about 22,500 per second, which is about 2.75 attempts per folio per second (one per scan pass over the region).
- **CPU:** khugepaged uses about 0.44 s of CPU per second.
- **2 MiB is different:** 256 collapses, then nothing more.

**Effect on the project's workloads (E12, 512 MiB, median of 3 passes, steady ns/op).** "No huge pages" means the `disabled` policy:

| page size khugepaged collapses to | dense matrix | dense chase | E12 `collapse_alloc` total vs at most the folios needed |
|---|---|---|---|
| none (no huge pages) | 604–621 | 110–114 | — |
| 16 kB | **709** | 122 | 2.39 M vs ~0.79 M |
| 64 kB | **716** | 114 | 1.20 M vs ~0.20 M |
| 256 kB | 637 | 129 | 0.43 M vs ~0.05 M |
| 1 MiB | 622 | 108 | 0.13 M vs ~0.01 M |
| 2 MiB | 607 | 98 | 6,144 = exactly the folios needed |

The smaller the size, the more folios there are, the more futile attempts each scan makes, and the larger the slowdown.

## Root cause in `mm/khugepaged.c` (7.3.8)

1. **The scan doesn't tell new memory from memory it already collapsed.** `collapse_scan_pmd()` (line 1600) sets one bit per present PTE in `cc->mthp_present_ptes` (line 1735), whatever the order of the folio behind it. A range mapped by 64 kB folios looks the same as one mapped by 4 KiB pages. Only a PMD-mapped range exits early (`SCAN_PMD_MAPPED`).
2. **`mthp_collapse()` (line 1498) therefore proposes every 64 kB block** as a candidate, on every scan, and calls `collapse_huge_page()` for it.
3. **`collapse_huge_page()` (line 1287) does the expensive work first:**
   - `alloc_charge_folio()` (line 1304) allocates and memcg-charges a new folio. That is what increments `collapse_alloc`.
   - `mmap_write_lock(mm)` (line 1348).
   - `pmdp_collapse_flush()` (line 1382) unmaps the whole PTE table and flushes the TLB for the 2 MiB range.
4. **Only then does it check.** `__collapse_huge_page_isolate()` (line 1389) finds `folio_order(folio) >= order` (line 759, next to a `TODO` about partially mapped folios) and returns `SCAN_PTE_MAPPED_HUGEPAGE`.
5. **Back-out:** `pmd_populate()` puts the table back, the lock is released and the new folio is freed. `mthp_collapse()` treats this as "done" and moves on to the next block. The next scan starts over.

The steps that are actually wasted:
- a 64 kB allocation and memcg charge, and their release;
- a write hold on `mmap_lock`, which blocks page faults and `mmap`/`munmap` in the process;
- a TLB flush of a 2 MiB range the program is using.

That last cost is the most likely cause of the steady-state slowdown. It's an inference: we did not count TLB shootdowns.

## Upstream status

The mTHP collapse support was merged after a long review: Nico Pache's "khugepaged: mTHP support", posted from v12 in October 2025 to at least v19 in June 2026, with one revision tagged for 7.2. The review threads discuss the general problem:
- an RFC patch "khugepaged: skip collapsing mTHP to smaller orders";
- "khugepaged: avoid unnecessary mTHP collapse attempts" (v12 13/15), an early bail-out after failures;
- a shmem mTHP collapse RFC that skips folios above the highest enabled order on rescan.

7.3.8 has none of these fixes for anonymous memory. We found no report of this specific endless retry and its cost. The search covered public list archives only, so an existing report on linux-mm or the kernel bugzilla can't be ruled out.

**Possible fix:** during `collapse_scan_pmd()`, treat a naturally aligned PTE range already mapped by a folio of order ≥ the candidate order as done, and leave it out of the bitmap. Alternatively, have `mthp_collapse()` check this before `collapse_huge_page()`, so that nothing is allocated, locked or flushed.

## Scope and limits

- **Scan rate:** we used an aggressive rate (100 ms, 65,536 pages). At the defaults (10 s, 4,096 pages) the attempts are about 1,600× rarer, but they never stop while the region lives.
- **Hardware:** one Intel CPU, inside a KVM guest. On CPUs that coalesce contiguous PTEs (AMD, arm64), mTHP gives a real TLB benefit, and the cost of the flushes relative to that benefit may differ.
- **When it happens:** only when khugepaged collapses to an mTHP size, i.e. an mTHP size is enabled and 2 MiB is not. If 2 MiB is also enabled, khugepaged picks 2 MiB first and the problem does not appear.

## Reproducer

Run as a user that can write the sysfs knobs (or use `sudo tee`). Restore the original values afterwards.

```bash
T=/sys/kernel/mm/transparent_hugepage
echo 100     | sudo tee $T/khugepaged/scan_sleep_millisecs
echo 65536   | sudo tee $T/khugepaged/pages_to_scan
echo 511     | sudo tee $T/khugepaged/max_ptes_none
echo never   | sudo tee $T/hugepages-2048kB/enabled
echo madvise | sudo tee $T/hugepages-64kB/enabled
```

```python
import mmap, time, subprocess
T = "/sys/kernel/mm/transparent_hugepage/hugepages-64kB/stats/"
rd = lambda n: int(open(T + n).read())
kpid = subprocess.run(["pgrep", "-x", "khugepaged"], capture_output=True, text=True).stdout.split()[0]
def kcpu():
    f = open(f"/proc/{kpid}/stat").read().rsplit(")", 1)[1].split()
    return (int(f[11]) + int(f[12])) / 100
N = 512 << 20
m = mmap.mmap(-1, N, flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS)
for off in range(0, N, 4096):
    m[off] = 1                      # populate with 4 KiB pages first
m.madvise(mmap.MADV_HUGEPAGE)       # make the VMA eligible for khugepaged
c0, k0 = rd("collapse_alloc"), kcpu()
for t in range(1, 11):
    time.sleep(1)
    print(f"t={t}s nr_anon={rd('nr_anon')} collapse_alloc=+{rd('collapse_alloc') - c0} khugepaged_cpu={kcpu() - k0:.2f}s")
```

Expected on 7.3.8: `nr_anon` reaches and stays at 8,192 (plus any other 64 kB folios on the system), while `collapse_alloc` and khugepaged's CPU time keep growing linearly.

## Sources

- [RFC v2 9/9 khugepaged: skip collapsing mTHP to smaller orders](https://www.mail-archive.com/linux-trace-kernel@vger.kernel.org/msg05596.html)
- [PATCH v12 13/15 khugepaged: avoid unnecessary mTHP collapse attempts](http://www.mail-archive.com/linux-trace-kernel@vger.kernel.org/msg15488.html)
- [PATCH 7.2 v16 00/13 khugepaged: mTHP support](https://ratatoskr.run/lkml/2026/04/3519474/t)
- [PATCH mm-unstable v19 khugepaged series](https://ratatoskr.run/linux-doc/2026/06/17094871/t)
- [RFC v2 add shmem mTHP collapse support](https://ratatoskr.run/lkml/2026/06/17114070/t)
- [PATCH v4 mm/khugepaged: several cleanups](https://ratatoskr.run/lkml/2026/08/17396559/t)
- [LKML: PATCH v12 khugepaged: mTHP support](https://lkml.org/lkml/2025/10/22/1788)
- Linux 7.3.8 source, `mm/khugepaged.c` (line numbers above refer to that release).
