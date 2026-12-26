#!/bin/bash
# No flag runs the plan only. --submit starts a new run, --resume reuses its own checkpoint.
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/environment.sh
cfg=${1:-configs/sft.yaml}
mode=${2:---dry-run}
case "$mode" in
    --dry-run) exec python -B main.py plan "$cfg" ;;
    --submit|--resume) ;;
    *) echo "Expected [config] [--dry-run|--submit|--resume]" >&2; exit 2 ;;
esac
name=$(python -B main.py plan "$cfg" --name-only)
d="experiments/$name"
if [[ "$mode" == --resume && ! -f "$d/inputs.json" ]]; then
    echo "Resume needs an existing prepared run" >&2
    exit 2
fi
python -B main.py prepare "$cfg"
mkdir -p "$d/logs"
exec 9>"$d/submit.lock"
flock -n 9
test ! -e "$d/result.json"
if [[ -s "$d/logs/jobs.tsv" ]]; then
    if [[ "$mode" != --resume ]]; then
        echo "Already submitted. Inspect logs/jobs.tsv before resuming." >&2
        exit 2
    fi
    active=$(squeue --noheader --user="$USER" --format="%A")
    if grep -Fxq -f <(cut -f2 "$d/logs/jobs.tsv") <<<"$active"; then
        echo "An earlier job is still active" >&2
        exit 2
    fi
fi
activate_peft
python -B -c 'from src.utils.model import base_path; import src.sft.train_lora; print(base_path())'
opts=(--parsable -A "$ACCOUNT" --qos="$QOS" -p "$PARTITION" --cpus-per-task=8
      --mem=64G --gres=gpu:1 --output="$PWD/$d/logs/%x-%j.log")
dependency=()
if [[ ! -e "$d/records/done.json" ]]; then
    id=$(sbatch "${opts[@]}" -J mem-train --time="$TRAIN_TIME" scripts/train.sh "$name")
    id=${id%%;*}
    printf 'train\t%s\n' "$id" | tee -a "$d/logs/jobs.tsv"
    dependency=(--dependency="afterok:$id" --kill-on-invalid-dep=yes)
fi
eid=$(sbatch "${opts[@]}" "${dependency[@]}" -J mem-eval --time="$EVAL_TIME" scripts/evaluate.sh "$name")
printf 'eval\t%s\n' "${eid%%;*}" | tee -a "$d/logs/jobs.tsv"
