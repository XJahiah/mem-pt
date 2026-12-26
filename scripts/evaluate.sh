#!/bin/bash
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
source scripts/environment.sh
python -B main.py evaluate "$1"
