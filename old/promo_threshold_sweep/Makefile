# file: Makefile
# This package builds private copies; the THP submodule remains read-only

# Compile and inspect the planned samples
# make -C promo_threshold_sweep build
# make -C promo_threshold_sweep plan

# Authenticate, then run with temporary host-setting management
# sudo -v
# make -C promo_threshold_sweep run \
#     SWEEP_ARGS="--environment managed --enable-userfaultfd"

.DEFAULT_GOAL := help
package_root := $(dir $(abspath $(lastword $(MAKEFILE_LIST))))
PYTHON ?= python3
CC ?= cc
CFLAGS ?= -O2 -g -std=c99 -Wall -Wextra -Wpedantic
CPPFLAGS ?=
LDFLAGS ?=
LDLIBS ?= -pthread
SWEEP_ARGS ?=
RUN_DIR ?=
build_root := $(package_root)build
build_stamp := $(build_root)/stamp.json
sweep_objects := $(addprefix $(build_root)/objects/,sweep.o commons.o cjson.o thp_container.o thp_handler.o evaluation.o)
sweep_binary := $(build_root)/sweep

.PHONY: help build plan run analyse clean recover collect_src
help:
	@printf '%s\n' 'make plan       Print sample matrix only' 'make build      Compile only; no workloads run' 'make run        Build and run configured samples' 'make analyse RUN_DIR=results/<run_id>' 'make recover    Restore the shared supervisor journal' 'make clean      Remove this package build directory only' 'Use SWEEP_ARGS for driver overrides and CFLAGS/LDFLAGS for instrumentation.'

# this is empty, just to start the below rule
collect_src:

# The preparation stamp changes only when source, patch or compilation flags change.
$(build_stamp): collect_src
	cd "$(package_root)" && $(PYTHON) -B -m scripts.collect_src --cc "$(CC)" --cppflags="$(CPPFLAGS)" --cflags="$(CFLAGS)" --ldflags="$(LDFLAGS)" --ldlibs="$(LDLIBS)"

$(filter-out $(build_root)/objects/evaluation.o,$(sweep_objects)): $(build_root)/objects/%.o: $(build_stamp)
	@mkdir -p "$(@D)"
	$(CC) $(CPPFLAGS) -I"$(build_root)/source" $(CFLAGS) -pthread -MMD -MP -c "$(build_root)/source/$*.c" -o "$@"

$(build_root)/objects/evaluation.o: $(build_stamp)
	@mkdir -p "$(@D)"
	$(CC) $(CPPFLAGS) -I"$(build_root)/source" $(CFLAGS) -pthread -MMD -MP -c "$(build_root)/source/evaluation/evaluation.c" -o "$@"

$(sweep_binary): $(sweep_objects)
	$(CC) $(CFLAGS) $(LDFLAGS) $^ $(LDLIBS) -o "$@"

build: $(sweep_binary)

plan:
	$(PYTHON) -B "$(package_root)scripts/driver.py" --plan $(SWEEP_ARGS)

run: build
	$(PYTHON) -B "$(package_root)scripts/driver.py" --binary "$(sweep_binary)" $(SWEEP_ARGS)

analyse:
	$(PYTHON) -B "$(package_root)scripts/analyse.py" --run-dir "$(RUN_DIR)"

recover:
	$(PYTHON) -B "$(package_root)scripts/driver.py" --recover

clean:
	rm -rf -- "$(build_root)"

-include $(sweep_objects:.o=.d)
