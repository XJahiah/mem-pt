"""Separate preview, explicit billable calls and verified exports for new teacher runs."""

from src.memory import group, schema
from src.generation.generate import make_body
from src.generation.export import export
from src.generation.quality_check import verify
from src.utils.openai_client import completion
from src.utils.io import DATA, check, load, save, write, jsonl, run_dir


def teacher(stage, name, select=None, send=False):
    root = run_dir(name, new=True)
    check(root.name.startswith("teacher_"), "Use teacher_<name> for new teacher work")
    if not root.exists():
        root.mkdir(parents=True)
        write(root / ".managed", "mem-pt-v1\n")
    work = root / "teacher"

    def call(label, body):
        write(work / "prompts" / (label + ".md"), body["input"])
        if send:
            return completion(body, work / "responses" / (label + ".json"))

    if stage == "memory":
        tasks = schema.source()
        if select is not None:
            tasks = {int(select): tasks[int(select)]}
        checked = []
        for i, task in tasks.items():
            ans = call(f"task-{i}", schema.request(task))
            if send:
                checked.append(schema.validate(task, ans))
                save(work / f"tasks/{i}.json", ans)
        if send and select is None:
            write(work / "memory.jsonl", jsonl(checked))
        return len(tasks)
    source = work / "memory.jsonl"
    if not source.exists():
        check(not (work / "tasks").exists(), "Complete this memory batch before grouping")
        source = DATA / "memories/memory.jsonl"
    records = group.sources(source)
    if stage == "group":
        check(select is None, "Grouping uses all tasks")
        result = call("grouping", group.body(records))
        if send:
            group.grouped_prompts(records, result)
            save(work / "groups.json", result)
        return 1
    split = work / "groups.json"
    if not split.exists():
        check(source.parent == DATA / "memories", "Group the new memory batch before generation")
        split = DATA / "memories/groups.json"
    assigned = load(split)
    jobs = group.grouped_prompts(records, assigned)
    check(select is None or select in jobs, "Unknown group ID")
    out = []
    for g in assigned["groups"]:
        gid = g["group_id"]
        if select is not None and select != gid:
            continue
        ans = call(gid, make_body(gid, jobs[gid]))
        if send:
            verify(g, ans)
            save(work / f"groups/{gid}.json", ans)
            out.append(ans)
    if send and select is None:
        export(work, assigned, out)
    return len(jobs) if select is None else 1
