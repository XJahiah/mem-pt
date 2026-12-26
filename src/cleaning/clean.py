"""Replay the two frozen, dataset-specific review policies in an isolated scratch directory."""

import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from src.utils.io import ROOT, DATA, sha, check, load

POLICY = ROOT / "archive/legacy-code"
REVIEW = DATA / "cleaning"


def replay():
    # The historical rules include per-ID arithmetic checks and the 5521 transfer.
    # Do not run them on new rollouts, or in the live archive.
    with TemporaryDirectory(prefix="mem-pt-review-") as tmp:
        scratch = Path(tmp)

        def put(src, name):
            dest = scratch / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)

        for name in (
            "run.py",
            "audit_test.py",
            "bank1-audit/audit.py",
            "bank1-audit/answers.py",
            "bank1-clean/clean.py",
            "bank23-clean/clean.py",
            "bank23-clean/source.py",
            "bank23-clean/normalize.py",
            "bank23-clean/checks.py",
        ):
            put(POLICY / name, name)
        for name in (
            "bank1-audit/raw.jsonl",
            "bank1-audit/review.psv",
            "bank1-clean/decisions.psv",
            "bank23-clean/decisions.txt",
            "bank23-clean/qwen_flags.jsonl",
            "bank23-clean/review_info.json",
            "bank23-clean/raw.jsonl",
        ):
            put(REVIEW / name, name)
        put(DATA / "raw/train.jsonl", "train.jsonl")
        put(DATA / "rollouts/train_questions.csv", "gsm8k32-results/train_questions.csv")
        put(
            DATA / "synthetic/bank1-sft.jsonl",
            "bank1-sft-design/v2/sol-generation/bank1-sft.jsonl",
        )
        for stage in ("bank1-clean", "bank23-clean"):
            for file, expected in load(REVIEW / stage / "summary.json")["input_sha256"].items():
                check(sha(scratch / file) == expected, f"Review input differs: {file}")
            subprocess.run(
                [sys.executable, "-B", "-X", "utf8", stage + "/clean.py"],
                cwd=scratch,
                check=True,
                stdout=subprocess.DEVNULL,
            )
            # Windows produced CRLF for Bank 1 JSONL and both summaries. Bank 2/3
            # verifies the exact historical hashes. Restore only those line endings
            # in the temporary replay, then compare the complete byte sequences.
            for reference in (REVIEW / stage).rglob("*"):
                if not reference.is_file():
                    continue
                rel = reference.relative_to(REVIEW)
                if len(rel.parts) == 2 and reference.name != "summary.json":
                    continue
                rebuilt = scratch / rel
                if reference.name == "summary.json" or (
                    stage == "bank1-clean" and reference.suffix == ".jsonl"
                ):
                    data = rebuilt.read_bytes().replace(b"\r\n", b"\n")
                    rebuilt.write_bytes(data.replace(b"\n", b"\r\n"))
                check(sha(rebuilt) == sha(reference), str(rel))
        from src.cleaning.verify import verify

        return verify()
