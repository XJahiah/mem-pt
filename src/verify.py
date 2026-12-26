"""Entry point for offline checks on Windows and Linux."""

from src.utils.io import ROOT, PORTABLE, SNAPSHOT, check, load, sha
from src.cleaning import audit, clean, verify as banks
from src.memory import verify as teacher
from src.sft import verify as sft
from src.evaluation.compare import compare


def preserved():
    index = ROOT / "archive/index"
    local = index / "local-original.json"
    hpc = index / "hpc3-original.sha256"
    if PORTABLE:
        expected = load(SNAPSHOT / "manifest.json")["files"]
    elif local.is_file():
        expected = load(local)
    elif hpc.is_file():
        expected = {
            name: h for h, name in (s.split("  ", 1) for s in hpc.read_text().splitlines())
        }
        for spec in (index / "hpc3-links.txt").read_text().splitlines():
            name, target = spec.split(" ", 1)
            p = ROOT / name
            check(p.is_symlink() and str(p.readlink()) == target, name)
    else:
        raise FileNotFoundError("No original inventory on this machine")
    for name, digest in expected.items():
        if PORTABLE:
            check((ROOT / name).resolve().is_relative_to(ROOT), "Invalid snapshot path")
        check(sha(ROOT / name) == digest, name)
    return len(expected)


def verify(full=False):
    result = {}
    result["banks"] = clean.replay() if full else banks.verify()
    result["memory"] = teacher.verify()
    result["steps"] = sft.verify()
    result["scores"] = {k: v["correct"] for k, v in compare().items()}
    check(list(result["scores"].values()) == [1129, 909, 898, 885, 918], "Historical scores")
    if full:
        result["rollouts"] = audit.audit()
        result["original_files"] = preserved()
        shared = ROOT / "archive/index/history-shared.json"
        if not PORTABLE and shared.exists():
            for path, digest in load(shared).items():
                check(sha(ROOT / path) == digest, path)
    return result
