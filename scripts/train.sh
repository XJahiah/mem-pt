#!/bin/bash
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
source scripts/environment.sh
activate_peft
export OMP_NUM_THREADS=2
python -B main.py train "$1"
