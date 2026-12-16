# Shared settings and helpers, sourced by every script in installation/scripts.
# Every path can be overridden from the environment. The study's harness (thp_study/run_external.py)
# expects the defaults: benchmarks in ~/benchmarks and the GraphBench venv in ~/gb-env.

BENCH_DIR=${BENCH_DIR:-$HOME/benchmarks}                                   # benchmark sources and builds
PROJECT=${PROJECT:-$HOME/gregory/CS477-Proj-THP_Benchmarking}             # the THP project (handler, thp_study)
SWEEP=${SWEEP:-$HOME/gregory/promo_threshold_sweep}                       # promotion-threshold sweep (E13)
THP_VENV=${THP_VENV:-$HOME/gregory/.venv-thp}                             # analysis / plotting venv
GB_ENV=${GB_ENV:-$HOME/gb-env}                                            # GraphBench (PyTorch CPU) venv
VNG_VENV=${VNG_VENV:-$BENCH_DIR/venv-vng}                                 # virtme-ng, to boot test kernels in QEMU
JOBS=${JOBS:-$(( $(nproc) > 2 ? $(nproc) - 2 : 1 ))}                      # build parallelism
INSTALL_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
FILES=$INSTALL_DIR/files
export PATH=$HOME/.local/bin:$PATH

# Pinned versions (the ones the study ran with; set to "" to take the latest).
FLEETBENCH_COMMIT=${FLEETBENCH_COMMIT-4ec2407480a0bc5f0a5129ea3354f61ad4043436}
GAPBS_COMMIT=${GAPBS_COMMIT-941462c7c42e786e4e006a9211b0576ef78d23f7}
VMITOSIS_COMMIT=${VMITOSIS_COMMIT-25b5ede02e6e5cfe9dc05e5cae5d904bc64006ff}
BPF_FAULT_LINUX_COMMIT=${BPF_FAULT_LINUX_COMMIT-be9053ef5a317b57b2a35948a595921f470f13e1}
LINUX73_VERSION=${LINUX73_VERSION:-7.3.8}

log() { printf '\033[1;34m[%s]\033[0m %s\n' "$(basename "$0" .sh)" "$*"; }
die() { printf '\033[1;31m[%s] ERROR:\033[0m %s\n' "$(basename "$0" .sh)" "$*" >&2; exit 1; }
apt_install() { sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -q "$@"; }

# clone_at <url> <dir> <commit|"">: clone once, then check out the pinned commit.
clone_at() {
    local url=$1 dir=$2 commit=$3
    [ -d "$dir/.git" ] || git clone -q "$url" "$dir" || die "git clone $url"
    if [ -n "$commit" ]; then
        git -C "$dir" fetch -q --depth 1 origin "$commit" 2>/dev/null || true
        git -C "$dir" checkout -q "$commit" || die "checkout $commit in $dir"
    fi
    log "$dir at $(git -C "$dir" rev-parse --short HEAD)"
}
