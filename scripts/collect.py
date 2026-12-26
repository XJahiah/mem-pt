"""Copy a completed HPC3 experiment, including its adapter, without touching prior runs."""

import argparse
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.utils.io import RUNS, load, sha, run_dir, check, lines
from src.evaluation.evaluate import score


def collect(name):
    dest = run_dir(name, new=True)
    check(not dest.exists(), "Target already exists")
    RUNS.mkdir(parents=True, exist_ok=True)
    remote = (
        "cd ~/gsm8k32/experiments/"
        + name
        + " && test -s result.json && tar --exclude='records/resume*' -czf - "
        + "config.yaml inputs.json train.jsonl records model test logs result.json test-protocol.json"
    )
    with TemporaryDirectory(dir=RUNS, prefix=".collect-") as stage:
        target = Path(stage) / name
        with subprocess.Popen(
            ["ssh", "-o", "BatchMode=yes", "hpc3", remote], stdout=subprocess.PIPE
        ) as proc:
            with tarfile.open(fileobj=proc.stdout, mode="r|gz") as tar:
                for entry in tar:
                    path = target / entry.name
                    check(
                        path.resolve().is_relative_to(target.resolve())
                        and ".." not in path.parts
                        and ":" not in entry.name,
                        "Unsafe archive member",
                    )
                    if entry.isdir():
                        continue
                    check(entry.isfile(), "Expected regular file")
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with path.open("xb") as out:
                        shutil.copyfileobj(tar.extractfile(entry), out)
            check(proc.wait() == 0, "Transfer failed")
        result = load(target / "result.json")
        digest = sha(target / "model/adapter_model.safetensors")
        meta = load(target / "inputs.json")
        check(
            digest
            == result["adapter"]
            == load(target / "records/done.json")["history"][-1]["sha256"],
            "Weights",
        )
        check(sha(target / "train.jsonl") == meta["dataset"]["sha256"], "Training data")
        check(sha(target / "config.yaml") == meta["config_sha256"], "Config")
        check(len(lines(target / "records/steps.jsonl")) == meta["steps"], "Incomplete logs")
        _, actual = score(target / "test", digest)
        check(actual["correct"] == result["correct"], "Score changed")
        check(
            target.resolve().parent == Path(stage).resolve()
            and dest.resolve().parent == RUNS.resolve()
            and not dest.exists(),
            "Unexpected target",
        )
        target.rename(dest)
    print(dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    collect(parser.parse_args().name)
