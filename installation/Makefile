# THP study: install the benchmarks and kernels, run the experiments, regenerate the summaries.
# `make help` lists the targets. Paths: scripts/lib.sh (BENCH_DIR, PROJECT, SWEEP, THP_VENV, GB_ENV, JOBS).
S := scripts

.PHONY: help all deps benchmarks redis fleetbench tcmalloc gapbs gups graphbench project test \
        kernel-bpf kernel-bpf-install kernel-73 kernel-73-install vng boot-list \
        list run analyse

help:
	@echo "Install (6.8 host):"
	@echo "  make all                 deps + every benchmark + the THP project, then the smoke tests"
	@echo "  make deps                apt packages, bazelisk"
	@echo "  make benchmarks          redis fleetbench tcmalloc gapbs gups graphbench"
	@echo "  make <benchmark>         one of them"
	@echo "  make project             THP project workloads, interposer, analysis venv, threshold sweep"
	@echo "  make test                smoke-test every benchmark (scripts/run/smoke_test.sh)"
	@echo "Kernels (never reboot; GRUB keeps 6.8 as default, the new kernel is armed for one boot):"
	@echo "  make kernel-bpf          build Linux 6.17 + bpf_fault (.deb) and the bpf interposer"
	@echo "  make kernel-bpf-install  install it, boot it once on the next reboot"
	@echo "  make kernel-73           build mainline Linux 7.3.8 (.deb)"
	@echo "  make kernel-73-install   install it, boot it once on the next reboot"
	@echo "  make vng                 QEMU test VM for the bpf_fault kernel (no host reboot)"
	@echo "  make boot-list           installed kernels and the GRUB state"
	@echo "Experiments:"
	@echo "  make list                every experiment, its kernel and what it measures"
	@echo "  make run EXP='E1 E6'     run experiments (resumable; host settings restored afterwards)"
	@echo "  make analyse [EXP=...]   regenerate summaries and figures from the saved results"

all: deps benchmarks project test

deps:
	$(S)/install/deps.sh

benchmarks: redis fleetbench tcmalloc gapbs gups graphbench

redis fleetbench gapbs gups graphbench project:
	$(S)/install/$@.sh

tcmalloc: fleetbench
	$(S)/install/tcmalloc.sh

test:
	$(S)/run/smoke_test.sh

kernel-bpf:
	$(S)/kernel/bpf_fault_build.sh
kernel-bpf-install:
	$(S)/kernel/bpf_fault_install.sh
kernel-73:
	$(S)/kernel/linux73_build.sh
kernel-73-install:
	$(S)/kernel/linux73_install.sh
vng:
	$(S)/kernel/vng.sh setup
boot-list:
	$(S)/kernel/boot.sh list

list:
	@$(S)/run/experiment.sh list

run:
	@test -n "$(EXP)" || { echo "usage: make run EXP='E1 E6'  (make list)"; exit 1; }
	$(S)/run/experiment.sh $(EXP)

analyse:
	$(S)/run/analyse.sh $(EXP)
