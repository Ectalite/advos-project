#!/usr/bin/env bash
# Smoke-test every installed benchmark (redis, fleetbench, GAPBS, GUPS, GraphBench): one short run each.
# final summary; per-check output goes to ~/benchmarks/test_logs/<check>.log.
set -u
source "$(dirname "$0")/../lib.sh"; B=$BENCH_DIR
LOGS=$B/test_logs
mkdir -p "$LOGS"
PASS=0; FAIL=0; RESULTS=()

check() {  # check <name> <command...>
  local name=$1; shift
  local start=$SECONDS
  if "$@" > "$LOGS/$name.log" 2>&1; then
    RESULTS+=("PASS  $name ($((SECONDS - start)) s)"); PASS=$((PASS + 1))
  else
    RESULTS+=("FAIL  $name (rc=$?, $((SECONDS - start)) s, see test_logs/$name.log)"); FAIL=$((FAIL + 1))
  fi
  echo "${RESULTS[-1]}"
}

# ---- redis
redis_test() {
  redis-server --port 6390 --save '' --appendonly no --daemonize yes --logfile "$LOGS/redis-server.log" || return 1
  for _ in $(seq 50); do redis-cli -p 6390 ping 2>/dev/null | grep -q PONG && break; sleep 0.1; done
  local rc=0
  redis-benchmark -p 6390 -q -n 100000 -c 50 -t set,get,lpush,lpop || rc=1
  redis-cli -p 6390 shutdown nosave >/dev/null 2>&1
  return $rc
}
check redis redis_test

# ---- fleetbench: run the first default test of each binary for a short time
fleet_test() {  # fleet_test <workload/target>
  local bin=$B/fleetbench/bazel-bin/fleetbench/$1 first
  first=$(GLIBC_TUNABLES=glibc.pthread.rseq=0 "$bin" --benchmark_list_tests 2>/dev/null | head -1)
  [ -n "$first" ] || return 1
  echo "test: $first"
  first=$(printf '%s' "$first" | sed 's/[][\.*^$()+?{}|]/\\&/g')
  GLIBC_TUNABLES=glibc.pthread.rseq=0 timeout 900 "$bin" --benchmark_filter="^${first}\$" \
    --benchmark_min_time=0.1s --benchmark_counters_tabular=true
}
for t in proto/proto_benchmark swissmap/swissmap_benchmark libc/mem_benchmark tcmalloc/empirical_driver \
         compression/compression_benchmark hashing/hashing_benchmark stl/cord_benchmark \
         rpc/rpc_benchmark simd/simd_benchmark; do
  check "fleetbench_${t%%/*}" fleet_test "$t"
done

# ---- gapbs
check gapbs_make_test make -C "$B/gapbs" test
gapbs_kernels() {
  for k in bfs pr cc; do OMP_NUM_THREADS=16 "$B/gapbs/$k" -g 20 -n 2 || return 1; done
}
check gapbs_kernels_g20 gapbs_kernels

# ---- gups (1 GiB table, the ready file must appear)
gups_test() {
  rm -f /tmp/alloctest-bench.ready
  "$B/vmitosis-workloads/bin/bench_gups_st" 1 && [ -e /tmp/alloctest-bench.ready ]
}
check gups_1GiB gups_test

# ---- graphbench workload (memory-capped so a huge dataset cannot take the machine down)
gb_test() {  # gb_test <dataset> <epochs>
  cd "$B/graphbench" && sudo -n systemd-run --scope -q -p MemoryMax=26G -p MemorySwapMax=0 -- \
    sudo -n -u "$USER" env THP_MEM_ALLOC_ENABLE=1 timeout 3600 "$GB_ENV/bin/python" gb_workload.py "$1" "$2" "${3:-0}"
}
for ds in $(cat "$B/graphbench/datasets_smoke.txt" 2>/dev/null); do
  check "graphbench_$ds" gb_test "$ds" 2 50000   # first 50k graphs: a full algoreas task is ~1M graphs, ~20 min/epoch
done

echo
echo "== $PASS passed, $FAIL failed"
printf '%s\n' "${RESULTS[@]}" > "$LOGS/SUMMARY.txt"
echo "== $PASS passed, $FAIL failed" >> "$LOGS/SUMMARY.txt"
[ "$FAIL" -eq 0 ]
