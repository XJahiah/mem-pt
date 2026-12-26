"""Portable, self-contained viewer with selectable reference and candidate models."""

import json
from decimal import Decimal
from pathlib import Path
from src.utils.io import DATA, lines, write


def number(value):
    return format(Decimal(value), "f") if value is not None else "未提取"


def render(output, report, answers):
    questions = lines(DATA / "raw/test.jsonl")
    items = []
    for i, row in enumerate(questions):
        values = []
        for model in answers.values():
            r = model[i]
            values.append([r["correct"], number(r["pred"]), r["text"], r["tokens"]])
        items.append([i, row["question"], row["answer"], number(r["gold"]), values])
    payload = json.dumps(
        dict(models=report["models"], rows=items), ensure_ascii=False, separators=(",", ":")
    ).replace("<", r"\u003c")
    template = Path(__file__).with_name("report.html").read_text(encoding="utf8")
    write(output / "index.html", template.replace("REPORT_DATA", payload), replace=True)
