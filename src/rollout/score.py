"""Single scorer for rollout, baseline replay and adapter evaluation."""

import re
from decimal import Decimal

NUM = r"[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"


def norm(x):
    return str(Decimal(x.replace(",", "")).normalize()) if x else None


def parse(s):
    for method, pattern in [
        ("hash", r"####\s*\$?(" + NUM + r")\s*[.$]?"),
        ("box", r"\\boxed\{\s*\$?(" + NUM + r")\s*\}\s*[.$]?"),
        ("answer", r"(?:final answer|answer)\s*(?:is|:)\s*\$?(" + NUM + r")\s*[.$]?"),
    ]:
        m = re.search(pattern + r"\s*\Z", s.strip().replace("**", ""), re.I)
        if m:
            return norm(m[1]), method
    return None, "missing"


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
    boxes = list(re.finditer(r"\\boxed\s*\{\s*\$?\s*(" + NUM + r")\s*%?\s*\}", suffix))
    if boxes:
        last = boxes[-1]
        tail = suffix[last.end() :].strip()
        if (
            not re.search(r"[\n=+*/]|\\boxed", tail)
            and not re.match(r"^[-^]", tail)
            and len(tail) < 120
        ):
            return norm(last[1]), "boxed_final"
    if "####" in clean:
        # GSM8K gold answers are numeric, without currency or percent signs.
        first, _, rest = suffix.partition("\n")
        if rest.strip():
            m = re.fullmatch(NUM, first.strip())
            if m and re.findall(NUM, rest) == [m[0]] and not re.search(r"[=+*/]", rest):
                return norm(m[0]), "marked_repeated"
        m = re.fullmatch(r"\$?\s*(" + NUM + r")\s*(?:[%$]|[a-zA-Z]+)?\.?", suffix)
        if m:
            return norm(m[1]), "marked_number"
    return None, "missing"
