"""Ensure Bank 1 transfers are counted once and disjoint from the other final banks."""

from src.utils.io import DATA, lines, check, sha


def verify():
    seen = set()
    counts = {}
    for k, expected in ((1, 76), (2, 132), (3, 270)):
        f = DATA / f"banks/bank{k}.jsonl"
        stage = "bank1-clean" if k == 1 else "bank23-clean"
        check(sha(f) == sha(DATA / "cleaning" / stage / "banks" / f.name), f)
        rows = lines(f)
        check(len(rows) == expected, f)
        for r in rows:
            check(
                r["id"] not in seen
                and r["bank"] == k
                and r["n"] == 32
                and r["correct"] // 8 + 1 == k,
                r["id"],
            )
            seen.add(r["id"])
        counts[k] = len(rows)
    check(5521 in {r["id"] for r in lines(DATA / "banks/bank3.jsonl")}, "Lost #5521")
    return counts
