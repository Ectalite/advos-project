#!/usr/bin/env bash
# E14 offline pipeline: re-run E1's synthetic setup and E6's external set with the new 256/64
# promotion thresholds, next to the old 384/256 on the same boot (slides 7/9, VERDICT_5PCT.md).
#
# Runs unattended on kernel 6.8: build -> correctness -> synthetic (run_study.py E14)
# -> external (run_external.py, E6_SET=newpol, 60 runs). Resumable: runs with a DONE.json are skipped.
#
# Start detached (survives logout / closing the app):
#   setsid nohup thp_study/pipeline_e14.sh > /dev/null 2>&1 < /dev/null &
# Follow:  cat thp_study/results/E14_pipeline/latest/STATUS
#          tail -f thp_study/results/E14_pipeline/latest/pipeline.log
# Stop:    kill -- -<pid in PID file>   (then: make evaluation-recover; python3 thp_study/run_study.py --restore)
set -u -o pipefail

ROOT="$HOME/gregory/CS477-Proj-THP_Benchmarking"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT="$ROOT/thp_study/results/E14_pipeline/$STAMP"
mkdir -p "$OUT"
ln -sfn "$STAMP" "$ROOT/thp_study/results/E14_pipeline/latest"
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
settings() {
    echo "enabled: $(cat /sys/kernel/mm/transparent_hugepage/enabled)"
    echo "defrag: $(cat /sys/kernel/mm/transparent_hugepage/defrag)"
    echo "use_zero_page: $(cat /sys/kernel/mm/transparent_hugepage/use_zero_page)"
    echo "unprivileged_userfaultfd: $(cat /proc/sys/vm/unprivileged_userfaultfd)"
    echo "swap: $(swapon --show=NAME --noheadings | tr '\n' ' ')"
}

# ---------------------------------------------------------------- preflight
status "preflight"
case "$(uname -r)" in 6.8.*) ;; *) fail "expected a 6.8 kernel, running $(uname -r)";; esac
sudo -n true 2>/dev/null || fail "passwordless sudo (sudo -n) is required by the environment supervisor"
if pgrep -f "scripts/driver.py --binary|scripts.evaluation.driver|run_study.py|run_external.py" > /dev/null; then
    fail "another benchmark is running"
fi
{
    uname -a
    git -C "$ROOT" rev-parse HEAD
    git -C "$ROOT" status --porcelain
} > "$OUT/provenance.txt" 2>&1
git -C "$ROOT" diff > "$OUT/project.diff"
cp "$0" "$OUT/pipeline_e14.sh"
settings > "$OUT/settings_before.txt"

# ---------------------------------------------------------------- build
step build_project make -C "$ROOT" evaluation-build || fail "project build"
step build_interpose make -C "$ROOT/src/interpose" || fail "interposer build"

# ---------------------------------------------------------------- correctness
step correctness make -C "$ROOT" evaluation-correctness || fail "correctness run"
latest="$(ls -td "$ROOT"/results/*/ | head -1)"
python3 -c "import json,sys; m=json.load(open(sys.argv[1]+'manifest.json')); sys.exit(0 if m.get('all_samples_passed') else 1)" "$latest" \
    || fail "correctness samples failed: $latest"
status "correctness OK: $latest"

# ---------------------------------------------------------------- synthetic (E1 setup)
synthetic_rc=0
step synthetic bash -c "cd '$ROOT' && exec python3 thp_study/run_study.py E14" || synthetic_rc=$?
[ "$synthetic_rc" -eq 0 ] || status "warning: synthetic runs exited $synthetic_rc (continuing with external)"

# ---------------------------------------------------------------- external (E6 setup)
external_rc=0
step external bash -c "cd '$ROOT' && E6_SET=newpol E6_EXP=E14_external E6_REPS=3 exec python3 thp_study/run_external.py" \
    || external_rc=$?
[ "$external_rc" -eq 0 ] || status "warning: external runs exited $external_rc"

# Host settings must be back to their originals.
settings > "$OUT/settings_after.txt"
diff -q "$OUT/settings_before.txt" "$OUT/settings_after.txt" > /dev/null \
    || status "warning: host settings differ from before the run (see settings_before/after.txt)"

if [ "$synthetic_rc" -eq 0 ] && [ "$external_rc" -eq 0 ]; then
    status "DONE (results: thp_study/results/E14_newpol, thp_study/results/E14_external)"
else
    status "DONE WITH WARNINGS (synthetic rc=$synthetic_rc, external rc=$external_rc; see $OUT)"
fi
