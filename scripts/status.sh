#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
squeue -u "$USER" -o "%.14i %.14P %.18j %.12T %.12M %.12L %.25R"
if [[ $# -eq 1 ]]; then
    [[ "$1" =~ ^[A-Za-z0-9][A-Za-z0-9_-]*$ ]]
    d="experiments/$1"
    if [[ -f "$d/logs/jobs.tsv" ]]; then
        sacct -X -j "$(cut -f2 "$d/logs/jobs.tsv" | paste -sd, -)" -o JobID,JobName,State,Elapsed,ExitCode
    fi
    if [[ -f "$d/records/steps.jsonl" ]]; then tail -1 "$d/records/steps.jsonl"; fi
    if [[ -f "$d/result.json" ]]; then cat "$d/result.json"; fi
fi
