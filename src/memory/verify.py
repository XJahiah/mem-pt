"""Replay the approved requests without contacting an API or modifying data."""

from src.memory import schema, group
from src.generation.export import targets
from src.generation.reference_math import check as math_errors, FINAL
from src.utils.openai_client import encode, sha
from src.utils.io import DATA, CONFIG, lines, load, check


def verify():
    mem = DATA / "memories"
    approved = load(CONFIG / "approved.json")
    tasks = schema.source()
    memories = lines(mem / "memory.jsonl")
    manifest = lines(mem / "manifest.jsonl")
    check(
        set(tasks) == {x["task_id"] for x in memories} and len(memories) == len(tasks), "Task IDs"
    )
    for memory, job in zip(memories, manifest, strict=True):
        task = tasks[job["id"]]
        schema.validate(task, memory)
        body = schema.request(task, job["max_output_tokens"])
        check(
            sha(encode(body)) == job["request_sha256"]
            and sha(body["input"].encode()) == job["prompt_sha256"],
            job["id"],
        )
    sources = group.sources()
    check(sha(group.body(sources)["input"].encode()) == approved["grouping"], "Prompt 1")
    split = load(mem / "groups.json")
    prompts = group.grouped_prompts(sources, split)
    check({k: sha(p.encode()) for k, p in prompts.items()} == approved["generation"], "Prompt 2")
    saved = lines(DATA / "synthetic/bank1-groups.jsonl")
    check(not math_errors({r["group_id"]: r for r in saved}, FINAL), "Numerical mismatch")
    items = targets(split["groups"], saved)
    check(items == lines(DATA / "synthetic/bank1-sft.jsonl"), "Synthetic target mismatch")
    return dict(
        tasks=len(tasks),
        patterns=sum(m["E"]["error_pattern_num"] for m in memories),
        groups=len(prompts),
        items=len(items),
    )
