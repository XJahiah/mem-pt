"""Exercise submit and resume branches with stub commands in a private temp directory."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from src.utils.io import ROOT


@unittest.skipUnless(os.name == "posix" and shutil.which("bash"), "HPC3 bash test")
class Scheduler(unittest.TestCase):
    def test_no_live_scheduler(self):
        # Rewrite command names in a scratch copy so no branch can call Slurm.
        with tempfile.TemporaryDirectory() as name:
            d = Path(name)
            (d / "scripts").mkdir()
            script = (ROOT / "scripts/submit.sh").read_text(encoding="utf8")
            stub = script.replace("sbatch ", "fake_submit ").replace("squeue ", "fake_queue ")
            stub = stub.replace(
                'exec python -B main.py plan "$cfg"', 'python -B main.py plan "$cfg"; exit 0'
            )
            self.assertNotIn("sbatch ", stub)
            self.assertNotIn("squeue ", stub)
            (d / "scripts/submit.sh").write_text(stub)
            (d / "scripts/environment.sh").write_text(
                """
ACCOUNT=demo PARTITION=debug QOS=normal TRAIN_TIME=00:30:00 EVAL_TIME=00:15:00
activate_peft() { true; }
python() {
  if [[ "$*" == *--name-only* ]]; then echo testdemo; fi
  if [[ "$*" == *prepare* ]]; then
    mkdir -p experiments/testdemo
    touch experiments/testdemo/inputs.json
  fi
  return 0
}
fake_queue() { echo "${TEST_ACTIVE:-}"; }
fake_submit() {
  echo "$*" >> submissions
  wc -l < submissions
}
"""
            )

            def command(flag, active="", ok=True):
                r = subprocess.run(
                    ["bash", "scripts/submit.sh", "demo", flag],
                    cwd=d,
                    capture_output=True,
                    text=True,
                    env=dict(os.environ, TEST_ACTIVE=active),
                )
                self.assertEqual(r.returncode == 0, ok, r.stderr)

            command("--dry-run")
            self.assertFalse((d / "submissions").exists())
            command("--submit")
            jobs = (d / "submissions").read_text().splitlines()
            self.assertEqual(len(jobs), 2)
            self.assertIn("--dependency=afterok:1", jobs[1])
            command("--submit", ok=False)
            command("--resume", "2", ok=False)
            (d / "experiments/testdemo/records").mkdir()
            (d / "experiments/testdemo/records/done.json").touch()
            command("--resume")
            jobs = (d / "submissions").read_text().splitlines()
            self.assertEqual(len(jobs), 3)
            self.assertIn("scripts/evaluate.sh", jobs[2])
            self.assertNotIn("--dependency=", jobs[2])
            (d / "experiments/testdemo/result.json").touch()
            command("--resume", ok=False)
