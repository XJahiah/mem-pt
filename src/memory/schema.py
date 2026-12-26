"""Build a reproducible one-question OpenAI Responses request, without network I/O."""

import hashlib
import json
import re
from decimal import Decimal, ROUND_HALF_UP
from src.utils.io import DATA, ROOT, config

CLEAN = DATA / "cleaning/bank1-clean"
PARAMS = config("memory")
TEACHER = PARAMS["model"]
STUDENT = config("model")["name"]
TEMPLATE = (ROOT / "prompts/memory_extraction.md").read_text(encoding="utf8").strip()
TEXT_FIELDS = (
    "error_type",
    "error_principle",
    "missing_skill",
    "correct_strategy",
    "verification_rule",
)


def need(ok, label):
    if not ok:
        raise ValueError(label)


def js(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read(path):
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def index(rows):
    result = {row["id"]: row for row in rows}
    need(len(rows) == len(result), "duplicate ID")
    return result


def source():
    bank = index(read(DATA / "banks/bank1.jsonl"))
    raw = index([x for x in read(CLEAN / "review/eligible_rollouts.jsonl") if x["bank"] == 1])
    train = read(DATA / "raw/train.jsonl")
    need(len(bank) == 76 and bank.keys() == raw.keys(), "wrong task set")
    result = {}
    for i, b in sorted(bank.items()):
        items = raw[i]["outputs"]
        need(len(items) == b["n"] == 32 and b["bank"] == 1, i)
        need(train[i]["question"] == b["question"], i)
        need(train[i]["answer"].rsplit("####", 1)[-1].strip().replace(",", "") == b["gold"], i)
        need(
            sum(t["correct"] for t in items) == b["correct"] < 8
            and b["accuracy"] == b["correct"] / 32,
            i,
        )
        rows = []
        for j, t in enumerate(items):
            need(t["output_index"] == j and j in b[t["status"] + "_indices"], (i, j))
            need((t["status"] == "correct_final") == t["correct"], (i, j))
            rows.append(
                dict(
                    output_index=j,
                    correct=t["correct"],
                    pred=t["pred"],
                    status=(
                        "unusable"
                        if t["status"] == "unusable"
                        else "correct_final" if t["correct"] else "wrong_final"
                    ),
                    text=t["text"],
                )
            )
        result[i] = dict(
            memory_id=f"gsm8k_train_{i}",
            task_id=i,
            model_name=STUDENT,
            question=b["question"],
            gold_answer=b["gold"],
            reference_solution=train[i]["answer"],
            all_rollouts=rows,
            feedback=[],
        )
    return result


def capability(data):
    n = len(data["all_rollouts"])
    k = sum(row["correct"] for row in data["all_rollouts"])
    return dict(
        model=STUDENT, rollout_num=n, correct_num=k, failure_num=n - k, accuracy=k / n, bank=1
    )


def ratios(data):
    n = capability(data)["failure_num"]
    usable = sum(t["status"] == "wrong_final" for t in data["all_rollouts"])
    return {
        float((Decimal(k) / Decimal(n)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)): k
        for k in range(1, usable + 1)
    }


def render(data):
    slots = re.compile(r"^\{([a-z_]+)\}$", re.MULTILINE)
    keys = set(slots.findall(TEMPLATE))
    need(keys == set(data), ("template", keys.symmetric_difference(data)))

    def replace(match):
        k = match.group(1)
        v = data[k]
        if k == "all_rollouts":
            return "\n".join(js(t) for t in v)
        return v if isinstance(v, str) else js(v)

    return slots.sub(replace, TEMPLATE)


def obj(**fields):
    return dict(
        type="object", properties=fields, required=list(fields), additionalProperties=False
    )


def exact(v):
    return dict(type={str: "string", int: "integer", float: "number"}[type(v)], enum=[v])


def schema(data):
    text = {"type": "string"}
    pattern = obj(
        error_type=text,
        failure_ratio=dict(type="number", enum=list(ratios(data))),
        error_principle=text,
        error_triple=dict(type="array", items=text, minItems=3, maxItems=3),
        missing_skill=text,
        correct_strategy=text,
        verification_rule=text,
    )
    return obj(
        memory_id=exact(data["memory_id"]),
        task_id=exact(data["task_id"]),
        C=obj(**{k: exact(v) for k, v in capability(data).items()}),
        E=obj(
            error_pattern_num=dict(type="integer", minimum=0),
            error_patterns=dict(type="array", items=pattern),
        ),
        F=dict(type="array", items=text, maxItems=0),
    )


def request(data, max_output_tokens=None):
    max_output_tokens = max_output_tokens or PARAMS["max_output_tokens"]
    return dict(
        model=TEACHER,
        input=render(data),
        reasoning={"effort": PARAMS["effort"]},
        store=False,
        max_output_tokens=max_output_tokens,
        text={
            "format": dict(
                type="json_schema", name="task_memory", strict=True, schema=schema(data)
            )
        },
    )


def validate(data, memory):
    need(set(memory) == {"memory_id", "task_id", "C", "E", "F"}, "top-level fields")
    need(
        memory["memory_id"] == data["memory_id"] and memory["task_id"] == data["task_id"],
        "wrong task",
    )
    need(memory["C"] == capability(data) and memory["F"] == [], "wrong baseline or feedback")
    e = memory["E"]
    need(
        set(e) == {"error_pattern_num", "error_patterns"}
        and isinstance(e["error_patterns"], list),
        "E keys",
    )
    patterns = e["error_patterns"]
    need(e["error_pattern_num"] == len(patterns), "wrong error_pattern_num")
    need(len(patterns) > 0, "no patterns")
    allowed = ratios(data)
    for p in patterns:
        need(set(p) == {*TEXT_FIELDS, "error_triple", "failure_ratio"}, "pattern keys")
        need(isinstance(p["error_triple"], list) and len(p["error_triple"]) == 3, "triple")
        need(
            all(
                isinstance(s, str) and s.strip()
                for s in [*p["error_triple"], *(p[k] for k in TEXT_FIELDS)]
            ),
            "empty field",
        )
        need(
            p["error_triple"] != ["Condition", "Wrong Action", "Consequence"], "placeholder triple"
        )
        need(
            type(p["failure_ratio"]) in (int, float) and p["failure_ratio"] in allowed,
            "impossible ratio",
        )
    return memory
