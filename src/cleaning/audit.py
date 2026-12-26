"""Recheck the raw baseline and the candidate pool before applying review decisions."""

import csv
from collections import Counter
from src.utils.io import DATA, check, lines, load
from src.rollout.score import extract, norm
from src.rollout.split_bank import group


def audit():
    base = DATA / "rollouts"
    with (base / "train_questions.csv").open(encoding="utf-8-sig", newline="") as f:
        expected = list(csv.DictReader(f))
    src = lines(DATA / "raw/train.jsonl")
    check(len(expected) == len(src) == 7473, "Missing questions")
    counts = Counter()
    total = 0
    pos = 0
    for file in sorted((base / "train").glob("*.jsonl")):
        for row in lines(file):
            i = row["id"]
            check(i == pos and len(row["outputs"]) == 32, (file, i))
            gold = norm(src[i]["answer"].split("####")[-1].strip())
            hits = sum(extract(o["text"])[0] == gold for o in row["outputs"])
            old = expected[i]
            check(
                (
                    int(old["id"]),
                    int(old["correct"]),
                    int(old["n"]),
                    float(old["accuracy"]),
                    old["percent_group"],
                )
                == (i, hits, 32, hits / 32, group(hits)),
                i,
            )
            pos += 1
            counts[group(hits)] += 1
            total += hits
    summary = load(base / "train_summary.json")
    check(
        pos == len(src) and counts == summary["groups"] and total == summary["correct"],
        "Rollout drift",
    )
    return dict(questions=pos, outputs=32 * pos, correct=total, groups=dict(counts))
