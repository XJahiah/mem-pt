"""Build each SFT mixture from the original targets and the approved synthetic questions."""

import math
import re
from decimal import Decimal
from collections import Counter
from src.utils.io import CONFIG, DATA, config, lines, load, check, write, save, jsonl, sha, run_dir
from src.rollout.score import NUM

RECIPES = {"full": (), "synthetic_b23": (2, 3), "synthetic_b123": (2, 3, 1)}
SIZES = {"full": 7473, "synthetic_b23": 727, "synthetic_b123": 803}


def normalize(question):
    return re.sub("[^a-z0-9]", "", question.lower())


def build(recipe):
    check(recipe in RECIPES, f"Unknown dataset {recipe}")
    raw = lines(DATA / "raw/train.jsonl")
    test = lines(DATA / "raw/test.jsonl")
    check((len(raw), len(test)) == (7473, 1319), "Unexpected GSM8K split")
    rows = []

    def add(uid, source, sample):
        answer = sample["answer"]
        check(answer.count("####") == 1, uid)
        steps, value = answer.strip().split("####")
        steps = re.sub(r"<<[^<>]+>>", "", steps.strip())
        value = value.strip()
        check(steps and "<<" not in steps and ">>" not in steps and re.fullmatch(NUM, value), uid)
        rows.append(
            dict(
                uid=uid,
                source=source,
                question=sample["question"],
                answer=steps + "\n#### " + value,
            )
        )

    if recipe == "full":
        for i, row in enumerate(raw):
            add(f"train-{i}", "gsm8k_train", row)
    else:
        synth = lines(DATA / "synthetic/bank1-full.jsonl")
        targets = lines(DATA / "synthetic/bank1-sft.jsonl")
        check(len(synth) == 325, "Missing synthetic questions")
        for s, t in zip(synth, targets, strict=True):
            check(t == {k: s[k] for k in ("question", "answer")}, "Changed synthetic target")
            add("syn-" + s["item_id"], "synthetic", t)
        for bank in RECIPES[recipe]:
            for item in lines(DATA / f"banks/bank{bank}.jsonl"):
                i = item["id"]
                check(0 <= i < len(raw), i)
                original = raw[i]
                check(
                    item["bank"] == bank and item["n"] == 32 and item["correct"] // 8 == bank - 1,
                    i,
                )
                check(
                    item["question"] == original["question"]
                    and item.get("answer", original["answer"]) == original["answer"],
                    i,
                )
                check(
                    Decimal(item["gold"])
                    == Decimal(original["answer"].split("####")[-1].strip().replace(",", "")),
                    i,
                )
                add(f"train-{i}", f"bank{bank}", original)
    questions = {normalize(row["question"]) for row in rows}
    check(
        len(questions) == len({r["uid"] for r in rows}) == len(rows) == SIZES[recipe],
        "Unexpected count or duplicate questions",
    )
    check(not questions.intersection(normalize(r["question"]) for r in test), "Test overlap")
    return rows


def schedule(n, c):
    per = math.ceil(n / (c["micro"] * c["accum"]))
    total = per * c["epochs"]
    return total, math.ceil(total * c["warmup"])


def prepare(file, *, dry_run=False):
    cfg = config(file)
    name = cfg["experiment_name"]
    dest = run_dir(name, new=True)
    check(not name.startswith(("teacher_", "rollout_")), "Choose an SFT experiment name")
    c = cfg["training"]
    defaults = config("sft")["training"]
    check(set(c) == set(defaults), "Unrecognized or missing training fields")
    check(
        c["model"] == config("model")["name"]
        and c["precision"] == "bfloat16"
        and c["schedule"] == "cosine"
        and c["optimizer"] == "AdamW"
        and c["loss"] == "assistant_only"
        and c["packing"] is False,
        "Unsupported protocol",
    )
    check(
        all(
            type(c[k]) is int and c[k] > 0
            for k in ("rank", "epochs", "micro", "accum", "max_length")
        )
        and 0 < c["lr"] < 1
        and 0 <= c["warmup"] < 1,
        "Invalid training settings",
    )
    rows = build(cfg["dataset"])
    check(
        jsonl(rows) == (DATA / "sft" / (cfg["dataset"] + ".jsonl")).read_bytes(), "Dataset drift"
    )
    total, warm = schedule(len(rows), c)
    if dry_run:
        return name, dict(
            dataset=cfg["dataset"], n=len(rows), steps=total, warmup_steps=warm, lr=c["lr"]
        )
    if not dest.exists():
        dest.mkdir(parents=True)
        write(dest / ".managed", "mem-pt-v1\n")
    save(dest / "config.yaml", cfg)
    write(dest / "train.jsonl", jsonl(rows))
    meta = dict(
        dataset=dict(
            n=len(rows),
            counts=dict(Counter(r["source"] for r in rows)),
            sha256=sha(dest / "train.jsonl"),
        ),
        test_sha256=sha(DATA / "raw/test.jsonl"),
        model=config("model"),
        evaluation=config("evaluation"),
        steps=total,
        warmup_steps=warm,
        config_sha256=sha(dest / "config.yaml"),
    )
    save(dest / "inputs.json", meta)
    return name, meta


def inputs(name):
    dest = run_dir(name, new=True)
    meta = load(dest / "inputs.json")
    cfg = config(dest / "config.yaml")
    check(
        cfg["experiment_name"] == name and sha(dest / "config.yaml") == meta["config_sha256"],
        "Training config changed",
    )
    check(
        sha(dest / "train.jsonl") == meta["dataset"]["sha256"]
        and sha(DATA / "raw/test.jsonl") == meta["test_sha256"],
        "Dataset changed",
    )
    return dest, cfg["training"], meta
