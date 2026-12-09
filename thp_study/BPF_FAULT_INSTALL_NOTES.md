# Installing and using bpf_fault: difficulties found

bpf_fault (SOSP'26, `github.com/bpf-fault`) lets a BPF `struct_ops` program (`fault_ops.handle_page_fault`)
resolve page faults inside the kernel, synchronously in the faulting thread. We used it to port the
interposer's userfaultfd `selective` policy (`src/interpose/bpf/`). This file lists every problem we hit,
from installation to a working handler, and how each was solved.

Setup: host Ubuntu, kernel 6.8.0-149-generic; bpf_fault is a fork of Linux 6.17
(`github.com/bpf-fault/linux-bpf-fault`), installed as `6.17.0-bpf-fault+`.

## 1. It needs a custom kernel

bpf_fault is a patched kernel, not a module or a user-space library, so trying it means:

- building and installing a 6.17 kernel next to the distribution's 6.8;
- rebooting into it (the benchmarks cannot run on 6.8). On 6.8 the BPF library loads but the
  `fault_ops` struct_ops type does not exist: loading fails with `EPERM`. The interposer then falls back
  to pass-through (`create_failures`, `bpf_load_errno` in its stats), so a run on the wrong kernel
  "succeeds" without a single container. `pipeline5.sh` therefore also requires `"created": [1-9]` in the
  smoke-test stats.

Required config: `CONFIG_BPF_FAULT=y`, which depends on `USERFAULTFD`, `BPF_JIT`, `BPF_SYSCALL`, `64BIT` and
`PTE_MARKER_UFFD_WP`; plus `DEBUG_INFO_BTF` (struct_ops and CO-RE need the kernel's BTF).

## 2. Kernel build

| Problem | Fix |
|---|---|
| Missing build tools | installed `bison flex libelf-dev libssl-dev dwarves llvm libcap-dev libbpf-dev` |
| `make bindeb-pkg` failed | also needs `debhelper` and `libdw-dev` |
| A full distro config takes hours to build | started from `/boot/config-6.8...` + `make localmodconfig`, `LOCALVERSION=-bpf-fault`, `BPF_FAULT=y` |
| Only the image package is needed | installed `linux-image-6.17.0-bpf-fault+` with `dpkg -i` (not headers / libc-dev / dbg) |
| GRUB must keep booting 6.8 by default | `GRUB_DEFAULT=saved` + `grub-set-default` to 6.8; 6.17 is booted once with `grub-reboot` |

## 3. Testing without rebooting the machine (QEMU / virtme-ng)

Rebooting the shared benchmark machine to find bugs is expensive, so the handler was first tested in a
VM with `virtme-ng` (`vng`), in a venv `~/benchmarks/venv-vng`.

| Problem | Fix |
|---|---|
| `virtme-run not found` under `sudo` | pass the venv on the PATH: `sudo env PATH=$V:/usr/sbin:/usr/bin:/sbin:/bin vng ...` |
| Guest panic `VFS: Unable to mount root fs` | the `localmodconfig` kernel lacks 9p / virtiofs, which vng uses as the guest root. Built a second, test-only tree (`linux-vng`, `git clone --shared`) with `vng --kconfig` + the bpf_fault options; the installed kernel stays untouched |

## 4. Building the BPF program and the user-space side

| Problem | Fix |
|---|---|
| The bpf_fault libbpf API (`bpf_map__attach_fault_ops`, `bpf_link__fault_register/unregister`) is not in the distro `libbpf-dev` | build a static `libbpf.a` (`-fPIC`, linked into the `.so`) and `bpftool` from the kernel tree's `tools/` |
| `vmlinux.h` must contain `struct bpf_fault_ops_ctx` / `struct fault_ops` | generate it from the bpf_fault tree's `vmlinux` (`bpftool btf dump`), not from the running 6.8 kernel |
| `struct region` redefinition | the name exists in `vmlinux.h`; renamed `struct thp_bpf_region` |
| Parameter named `ctx` breaks `BPF_PROG()` | the macro uses `ctx` itself; renamed `fctx` |
| 32-bit atomics (`__sync_*` on `__u32`) rejected by clang | compile with `-mcpu=v3` |
| `link` clashed with libc's `link()` | renamed the global `fault_link` |
| Loading needs `CAP_BPF` + `CAP_PERFMON`, but the benchmarks must run as the normal user with `LD_PRELOAD` (setuid / file caps would set AT_SECURE and drop `LD_PRELOAD`) | the systemd unit gives `AmbientCapabilities=CAP_BPF CAP_PERFMON`; ambient caps are inherited by every benchmark process and do not set AT_SECURE. Checked in the VM as uid 1000 with `setpriv --ambient-caps` |

## 5. Verifier

The program compiled, but the 6.17 verifier rejected it twice; each was found only by loading it in the VM.

1. **`invalid access to map value ... R7 max value is outside of the allowed memory range`.** In the
   left scan of the contiguous run (`page - i`), the verifier lost the bound of the bitmap word index. Adding
   `& 7` was not enough: clang proved it redundant and removed it. Fix: `barrier_var(word)` before the mask.
2. **`BPF program is too large. Processed 1000001 insn`.** Two bit-by-bit loops of up to 511 steps each,
   with branches, exceed the verifier's 1M-instruction exploration budget. Fix: count the run a 64-bit word
   at a time (`ones_above` / `ones_below`, at most 8 steps per direction, popcount bit tricks since BPF has
   no `clz`). It was checked against the naive loop on 200,000 random bitmaps (0 mismatches).

## 6. Design limits of bpf_fault for THP

- The kernel always allocates an **order-0** zeroed folio and installs it when the handler returns 0;
  a handler cannot install a 2 MiB page, and bpf_fault bails out if the PMD is already huge. So the BPF
  side only counts touches; promotion (`unregister` + `MADV_HUGEPAGE` + `MADV_COLLAPSE`) stays in a user-space
  thread fed by a ring buffer.
- Returning non-zero means SIGBUS; the handler must always return 0, even when its map is full.
- `fork()` without `BPF_FAULT_FLAG_INHERIT` strips the flag from the child's VMAs (matches the
  interposer, whose forked children pass everything through).
- khugepaged treats bpf_fault VMAs like userfaultfd-armed ones (no background collapse while registered).

## 7. Behaviour differences found on 6.17 (affect both handlers)

1. **`MADV_COLLAPSE` returns EAGAIN while a region is still being written.** On 6.17, pages faulted after
   the call's single `lru_add_drain_all()` are not on the LRU yet (`SCAN_PAGE_LRU` / `SCAN_PAGE_COUNT` →
   EAGAIN), and immediate retries hit the same state. A standalone repro (`collapse_race`): 6.8 never fails;
   6.17 promotes only 2-15 of 32 regions with 4 immediate tries, but 32 of 32 with 4 tries spaced 200 µs or
   1 ms apart. Fix: the handlers' `madvise` is compiled to `thp_interpose_madvise()`, which sleeps
   `THP_INTERPOSE_COLLAPSE_BACKOFF_US` (1000) after an EAGAIN (counter `collapse_backoffs`). The selective
   handler in E8 therefore differs slightly from E6 on 6.8.
2. **`mremap` grow failed with EFAULT (bpf only).** The bpf first touch is so fast that a program can
   `mremap` a container while its promotions are still in flight; the mapping is then split into
   `MADV_HUGEPAGE` and `MADV_NOHUGEPAGE` VMAs, and a resizing `mremap` must stay within one VMA. Fix: on
   EFAULT after an eject, the interposer applies `MADV_HUGEPAGE` to the whole range (the VMAs merge) and
   retries once (counter `mremap_merges`). It fired in 7 of 8 bpf test runs and never under selective.
3. **fleetbench deadlocked under bpf (found during E8 on bare metal, not in the VM tests).** The BPF object was
   loaded lazily, on the first container creation. Under tcmalloc that first creation happens inside
   tcmalloc's `mprotect()` of a reserved range (reservation adoption) while tcmalloc holds its page-heap
   lock; libbpf's ELF parsing then calls `calloc`, which re-enters tcmalloc and waits on that lock forever
   (all threads in `futex`, 0 % CPU, until the runner's 30-min timeout). The userfaultfd backend does not
   allocate on that path, so selective was never affected. Fix: the interposer's constructor loads the
   program before `main()` (`thp_bpf_preload()`), when no program lock can be held; the lazy load stays as a
   fallback. Deployed at 17:20 on 2026-12-08; the bpf fleetbench runs before that (`clean` and `frag`, r0)
   were re-run with the fixed library and succeeded (e.g. 13 of 13 reservations adopted, 1,460 regions promoted).
4. **Ubuntu's `perf` refuses to run on this kernel** ("perf not found for kernel 6.17.0-bpf"): `/usr/bin/perf` is a
   wrapper that looks for `/usr/lib/linux-tools/$(uname -r)/perf`. The 6.8 binary counts the generic dTLB and
   page-fault events correctly on 6.17; `run_external.py` now falls back to it (override with `THP_PERF`).
   E8–E11 ran before this fix and have no `perf` data.

## 8. Build-system pitfall

`make -B` in `src/interpose/bpf` deleted the kernel tree's `vmlinux` twice: `vmlinux.h` listed
`$(KDIR)/vmlinux` as a prerequisite, so make tried to "rebuild" it with its implicit link rule
(`cc vmlinux.o -o vmlinux`), which fails and removes the target; `-B` was also passed down to bpftool's own
Makefile, which did the same. Fix: relink with `make vmlinux` in the kernel tree, an empty rule
`$(KDIR)/vmlinux: ;`, and sub-makes run under `env -u MAKEFLAGS -u MFLAGS`.

## Result of the pre-check (QEMU guest, 6.17, 512 MiB, 4 vCPUs)

| | no interposer | userfaultfd selective | bpf_fault |
|---|---|---|---|
| first touch, µs/page, 1 thread dense | 2.1 | 22.7 | 2.3 |
| first touch, µs/page, 4 threads dense | 0.53 | 9.7 | 0.82 |
| huge after a dense/random fill | 0 | 512 MiB | 512 MiB |

`interpose_test`: 8/8 ALL OK under bpf and under selective, as root and as uid 1000 with ambient caps.
