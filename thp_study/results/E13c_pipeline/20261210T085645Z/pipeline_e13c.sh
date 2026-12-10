#!/usr/bin/env bash
# E13c offline pipeline: EAGAIN requeue + selective_reclaim shrink-rule fix (finding 17).
#
# Runs unattended on kernel 6.8 (~1 h): build -> correctness -> requeue sweep (1,800 samples)
# -> reclaim runs (run_study.py E13c, 600 samples, temporary 4 GiB swap) -> summary.
# Host THP settings are changed per sample by the project's supervisor and restored after each step.
#
# Start detached (survives logout / closing the app):
#   setsid nohup thp_study/pipeline_e13c.sh > /dev/null 2>&1 < /dev/null &
# Follow:  cat thp_study/results/E13c_pipeline/latest/STATUS
#          tail -f thp_study/results/E13c_pipeline/latest/pipeline.log
# Stop:    kill -- -<pid in PID file>   (then: make evaluation-recover; python3 thp_study/run_study.py --restore)
set -u -o pipefail

ROOT="$HOME/gregory/CS477-Proj-THP_Benchmarking"
SWEEP="$HOME/gregory/promo_threshold_sweep"
VENV_PY="$HOME/gregory/.venv-thp/bin/python"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT="$ROOT/thp_study/results/E13c_pipeline/$STAMP"
mkdir -p "$OUT"
ln -sfn "$STAMP" "$ROOT/thp_study/results/E13c_pipeline/latest"
echo $$ > "$OUT/PID"
LOG="$OUT/pipeline.log"

status() { printf '%s %s\n' "$(date -u +%FT%TZ)" "$*" | tee -a "$LOG"; printf '%s\n' "$*" > "$OUT/STATUS"; }
fail() { status "FAILED: $*"; exit 1; }
# step <name> <command...>: output to <name>.log, returns the command's exit code.
step() {
    local name="$1"; shift
    status "START $name"
    "$@" >> "$OUT/$name.log" 2>&1
    local rc=$?
    status "END $name rc=$rc"
    return $rc
}

# ---------------------------------------------------------------- preflight
status "preflight"
case "$(uname -r)" in 6.8.*) ;; *) fail "expected a 6.8 kernel, running $(uname -r)";; esac
sudo -n true 2>/dev/null || fail "passwordless sudo (sudo -n) is required by the environment supervisor"
if pgrep -f "scripts/driver.py --binary|scripts.evaluation.driver|run_study.py|run_external.py" > /dev/null; then
    fail "another benchmark is running"
fi
[ "$(df --output=avail -k /var/tmp | tail -1)" -gt $((6 * 1024 * 1024)) ] || fail "need 6 GiB free in /var/tmp for the temporary swap file"
[ -x "$VENV_PY" ] || fail "plotting venv missing: $VENV_PY"
{
    uname -a
    git -C "$ROOT" rev-parse HEAD
    git -C "$ROOT" status --porcelain
} > "$OUT/provenance.txt" 2>&1
git -C "$ROOT" diff > "$OUT/project.diff"
cp "$0" "$OUT/pipeline_e13c.sh"

# ---------------------------------------------------------------- build
step build_project make -C "$ROOT" evaluation-build || fail "project build"
step build_interpose make -C "$ROOT/src/interpose" || fail "interposer build"
step build_sweep make -C "$SWEEP" build || fail "sweep build"

# ---------------------------------------------------------------- correctness
step correctness make -C "$ROOT" evaluation-correctness || fail "correctness run"
latest="$(ls -td "$ROOT"/results/*/ | head -1)"
python3 -c "import json,sys; m=json.load(open(sys.argv[1]+'manifest.json')); sys.exit(0 if m.get('all_samples_passed') else 1)" "$latest" \
    || fail "correctness samples failed: $latest"
status "correctness OK: $latest"

# ---------------------------------------------------------------- requeue sweep
sweep_rc=0
step sweep_requeue bash -c "cd '$SWEEP' && exec python3 -B scripts/driver.py --binary build/sweep \
    --environment managed --enable-userfaultfd --cpu 3 --promotion-cpu 4 \
    --workloads chase matrix --patterns dense random sparse contiguous scattered random_scattered \
    --partial-pages 64 128 256 384 --timings overlap settled \
    --no-grid --reference-thresholds 256/64 --variants base norequeue cpu norequeue_cpu \
    --reference-policies disabled always --repetitions 5" || sweep_rc=$?
sweep_run="$(sed -n 's/.*INFO.*: Results: //p' "$OUT/sweep_requeue.log" | tail -1)"
if [ -n "$sweep_run" ] && [ -d "$sweep_run" ]; then
    echo "$sweep_run" > "$OUT/SWEEP_RUN"
    step sweep_analyse bash -c "cd '$SWEEP' && exec '$VENV_PY' -B scripts/analyse.py --run-dir '$sweep_run'" \
        || status "warning: sweep analysis failed"
else
    status "warning: no sweep run directory found"
fi
[ "$sweep_rc" -eq 0 ] || status "warning: sweep driver exited $sweep_rc (continuing with reclaim)"

# ---------------------------------------------------------------- reclaim (shrink rule)
reclaim_rc=0
step reclaim bash -c "cd '$ROOT' && exec python3 thp_study/run_study.py E13c" || reclaim_rc=$?
[ "$reclaim_rc" -eq 0 ] || status "warning: reclaim runs exited $reclaim_rc"

# ---------------------------------------------------------------- summary
summary_args=()
[ -n "${sweep_run:-}" ] && summary_args=(--sweep-run "$sweep_run")
step summary bash -c "cd '$ROOT' && exec '$VENV_PY' -B thp_study/summarize_e13c.py ${summary_args[*]:-} --out '$OUT/E13c_SUMMARY.md'" \
    || status "warning: summary failed"
cp -f "$OUT/E13c_SUMMARY.md" "$ROOT/thp_study/E13c_SUMMARY.md" 2>/dev/null || true
[ -n "${sweep_run:-}" ] && [ -f "$sweep_run/summary.csv" ] && cp -f "$sweep_run/summary.csv" "$ROOT/thp_study/data/E13c_requeue_sweep_summary.csv"

# Host settings must be back to their originals.
{
    echo "enabled: $(cat /sys/kernel/mm/transparent_hugepage/enabled)"
    echo "defrag: $(cat /sys/kernel/mm/transparent_hugepage/defrag)"
    echo "unprivileged_userfaultfd: $(cat /proc/sys/vm/unprivileged_userfaultfd)"
    echo "swap: $(swapon --show=NAME --noheadings | tr '\n' ' ')"
} > "$OUT/settings_after.txt"

if [ "$sweep_rc" -eq 0 ] && [ "$reclaim_rc" -eq 0 ]; then
    status "DONE (summary: thp_study/E13c_SUMMARY.md)"
else
    status "DONE WITH WARNINGS (sweep rc=$sweep_rc, reclaim rc=$reclaim_rc; see $OUT)"
fi
