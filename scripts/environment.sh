# Source from the project root on HPC3.
set -euo pipefail
umask 077
source configs/hpc.env
export PATH="$CONDA_ENV/bin:$PATH" HF_HUB_OFFLINE=1 OMP_NUM_THREADS=1
export PYTHONUNBUFFERED=1 TOKENIZERS_PARALLELISM=false VLLM_NO_USAGE_STATS=1
export PYTHONDONTWRITEBYTECODE=1

activate_peft() {
    local pkg runtime="$PWD/experiments/.peft-runtime"
    mkdir -p "$runtime"
    for pkg in peft peft-0.15.2.dist-info accelerate accelerate-1.6.0.dist-info; do
        test -e "$PEFT_SITE/$pkg"
        if [[ ! -e "$runtime/$pkg" ]]; then
            ln -s "$PEFT_SITE/$pkg" "$runtime/$pkg"
        fi
        test "$(readlink "$runtime/$pkg")" = "$PEFT_SITE/$pkg"
    done
    export MEMPT_PEFT_RUNTIME="$runtime"
}
