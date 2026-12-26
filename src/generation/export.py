"""Export only student targets, never audit notes or the student's failed rollouts."""

from src.generation.quality_check import verify
from src.utils.io import check, jsonl, write


def targets(groups, results):
    rows = []
    for group, data in zip(groups, results, strict=True):
        verify(group, data)
        rows.extend({"question": r["question"], "answer": r["answer"]} for r in data["items"])
    check(len({r["question"].strip().casefold() for r in rows}) == len(rows), "Duplicate question")
    return rows


def export(folder, split, results):
    rows = targets(split["groups"], results)
    write(folder / "generated.jsonl", jsonl(results))
    write(folder / "candidate-sft.jsonl", jsonl(rows))
    return len(rows)
