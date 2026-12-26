"""One teacher assigns each task to one group using a most frequent error."""

import json
from src.utils.io import DATA, ROOT, check as require, config, lines
from src.utils.openai_client import object_of, many

HERE = ROOT / "prompts"


def sources(memory_file=DATA / "memories/memory.jsonl"):
    train = lines(DATA / "raw/train.jsonl")
    bank = lines(memory_file)
    records = {}
    for m in bank:
        tid = m["task_id"]
        require(tid not in records and m["C"]["bank"] == 1, f"Duplicate or wrong bank: {tid}")
        es = m["E"]["error_patterns"]
        maximum = max(p["failure_ratio"] for p in es)
        # Preserve the original order and every tied candidate. No semantic labels are assigned.
        patterns = [
            (
                p
                if p["failure_ratio"] == maximum
                else {k: p[k] for k in ("error_type", "failure_ratio")}
            )
            for p in es
        ]
        records[tid] = dict(
            task_id=tid,
            question=train[tid]["question"],
            reference_solution=train[tid]["answer"],
            C=m["C"],
            E=dict(error_pattern_num=len(es), error_patterns=patterns),
        )
    require(len(bank) == len(records) == 76, "Expected the 76 Bank 1 tasks")
    return records


def render(name, token, data):
    template = (HERE / name).read_text(encoding="utf-8")
    require(template.count(token) == 1, f"Check placeholder in {name}")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return template.replace(token, payload).rstrip() + "\n"


def grouped_prompts(records, result):
    require(
        isinstance(result, dict)
        and isinstance(result.get("groups"), list)
        and isinstance(result.get("review"), list),
        "Expected groups and review arrays",
    )
    assigned = set()
    prompts = {}

    def take(obj):
        require(isinstance(obj, dict), "Bad member or review record")
        tid = obj.get("task_id")
        require(
            type(tid) is int and tid in records and tid not in assigned,
            f"Unknown or duplicate task_id: {tid}",
        )
        assigned.add(tid)
        return tid

    def present(record, key):
        require(isinstance(record.get(key), str) and record[key].strip(), f"Missing {key}")

    for item in result["review"]:
        take(item)
        present(item, "reason")

    for group in result["groups"]:
        require(
            isinstance(group, dict)
            and isinstance(group.get("members"), list)
            and group["members"],
            "Empty or invalid group",
        )
        for k in ("rule", "contrast", "check"):
            present(group, k)
        src = []
        for m in group["members"]:
            tid = take(m)
            present(m, "evidence")
            e = m.get("e")
            d = records[tid]
            es = d["E"]["error_patterns"]
            require(type(e) is int and 1 <= e <= len(es), f"Bad e for {tid}")
            p = es[e - 1]
            require(
                p["failure_ratio"] == max(x["failure_ratio"] for x in es),
                f"Not a highest-frequency error: {tid}/E{e}",
            )
            src.append(
                dict(
                    task_id=tid,
                    e=e,
                    C=d["C"],
                    question=d["question"],
                    reference_solution=d["reference_solution"],
                    target=p,
                )
            )
        gid = "G" + str(min(r["task_id"] for r in src))
        require(group.get("group_id") == gid, f"Expected group_id {gid}")
        prompts[gid] = render(
            "question_generation.md", "{{GROUP_JSON}}", dict(group=group, sources=src)
        )
    require(assigned == set(records), f"Missing task IDs: {sorted(set(records)-assigned)}")
    return prompts


def body(records):
    cfg = config("memory")
    prompt = render("memory_grouping.md", "{{MEMORIES_JSON}}", list(records.values()))
    txt = {"type": "string"}
    integer = {"type": "integer"}
    m = object_of(task_id=integer, e=integer, evidence=txt)
    g = object_of(group_id=txt, members=many(m), rule=txt, contrast=txt, check=txt)
    schema = object_of(groups=many(g), review=many(object_of(task_id=integer, reason=txt)))
    return dict(
        model=cfg["model"],
        input=prompt,
        reasoning={"effort": cfg["effort"]},
        store=False,
        max_output_tokens=cfg["group_max_output_tokens"],
        stream=True,
        text={
            "format": {
                "type": "json_schema",
                "name": "teacher_groups",
                "strict": True,
                "schema": schema,
            }
        },
    )
