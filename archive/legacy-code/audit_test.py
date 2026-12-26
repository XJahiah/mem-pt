"""Rescore saved greedy answers without changing the original generation or scores."""
import csv
import json
import re
from decimal import Decimal
from pathlib import Path

from run import NUM, data, norm, parse


def extract(text):
    pred, method = parse(text)
    if pred is not None:
        return pred, method
    # Only accept explicit final-answer markers. Never search for the gold
    # number or assume that an arbitrary last number is the answer.
    clean = text.strip().replace("**", "").replace(r"\$", "$").replace(r"\%", "%")
    clean = re.sub(r"\\[()\[\]]", "", clean)
    clean = re.sub(r"(?:####\s*)+$", "", clean).strip()
    clean = re.sub(r"</?answer>|\\end\{(?:answer|document)[}>]", "", clean, flags=re.I).strip()
    suffix = clean.rsplit("####", 1)[-1].strip()
    boxes = list(re.finditer(r"\\boxed\s*\{\s*\$?\s*("+NUM+r")\s*%?\s*\}", suffix))
    if boxes:
        last = boxes[-1]
        tail = suffix[last.end():].strip()
        if (not re.search(r"[\n=+*/]|\\boxed", tail)
                and not re.match(r"^[-^]", tail)
                and len(tail) < 120):
            return norm(last[1]), "boxed_final"
    if "####" in clean:
        # GSM8K gold answers are numeric, without currency or percent signs.
        first, _, rest = suffix.partition("\n")
        if rest.strip():
            m = re.fullmatch(NUM, first.strip())
            if m and re.findall(NUM, rest) == [m[0]] and not re.search(r"[=+*/]", rest):
                return norm(m[0]), "marked_repeated"
        m = re.fullmatch(r"\$?\s*("+NUM+r")\s*(?:[%$]|[a-zA-Z]+)?\.?", suffix)
        if m:
            return norm(m[1]), "marked_number"
    return None, "missing"


def main():
    root = Path("debug1170107")
    gold = data("test")
    rows = []
    for path in sorted((root/"test").glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            q = json.loads(line)
            i = q["id"]
            assert i == len(rows)
            o, = q["outputs"]
            pred, method = extract(o["text"])
            value = format(Decimal(pred), "f") if pred is not None else ""
            assert o["pred"] is None or o["pred"] == pred
            rows.append(dict(id=i, prediction=value, method=method,
                             original_correct=o["correct"], correct=pred==gold[i]["gold"],
                             finish=o["finish"]))
    original = json.loads((root/"test_summary.json").read_text())
    assert len(rows) == len(gold) == original["questions"]
    assert sum(r["original_correct"] for r in rows) == original["correct"]
    correct = sum(r["correct"] for r in rows)
    result = dict(questions=len(rows), original_correct=original["correct"],
                  original_missing=original["missing"], correct=correct,
                  accuracy=correct/len(rows), missing=sum(r["method"]=="missing" for r in rows))
    with (root/"audit.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (root/"audit.json").write_text(json.dumps(result, indent=2))
    print(result)


if __name__ == "__main__":
    main()
