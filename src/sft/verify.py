"""Historical regression checks. Inputs are reconstructed without importing GPU libraries."""

import math
import random
from src.sft.prepare_dataset import build, SIZES, schedule
from src.utils.io import DATA, CONFIG, PORTABLE, config, lines, load, sha, run_dir, check, jsonl


def verify():
    for recipe in SIZES:
        original = DATA / "sft" / (recipe + ".jsonl")
        check(original.read_bytes() == jsonl(build(recipe)), recipe + " data drift")
    steps = {}
    for name in load(CONFIG / "history.json")[1:]:
        folder = run_dir(name)
        rec = folder / "records"
        spec = config(folder / "config.yaml")
        c = spec["training"]
        done = load(rec / "done.json")
        data = DATA / "sft" / (spec["dataset"] + ".jsonl")
        check(c == done["config"] and sha(data) == done["dataset"]["sha256"], name)
        check(done["model_config_sha256"] == config("model")["config_sha256"], name)
        rows = lines(data)
        total, warm = schedule(len(rows), c)
        points = lines(rec / "steps.jsonl")
        check(total == done["steps"] == len(points) and warm == done["warmup_steps"], name)
        per = total // c["epochs"]
        for i, point in enumerate(points):
            rate = c["lr"] * (
                i / warm if i < warm else (1 + math.cos(math.pi * (i - warm) / (total - warm))) / 2
            )
            check(
                point["step"] == i + 1
                and point["epoch"] == i // per + 1
                and math.isclose(rate, point["lr"], abs_tol=1e-14),
                (name, i),
            )
        for e, h in enumerate(done["history"], 1):
            if e < c["epochs"]:
                adapter = rec / f"epoch-{e}" / "adapter_model.safetensors"
                if PORTABLE or adapter.is_file():
                    check(adapter.is_file() and sha(adapter) == h["sha256"], f"{name} epoch {e}: git lfs pull")
            rng = random.Random(c["seed"] + e - 1)
            check(
                [r["uid"] for r in sorted(rows, key=lambda _: rng.random())]
                == load(rec / f"order-{e}.json"),
                name + " sample order",
            )
            batch = points[(e - 1) * per : e * per]
            count = sum(p["tokens"] for p in batch)
            loss = sum(p["tokens"] * p["loss"] for p in batch) / count
            check(
                sum(p["examples"] for p in batch) == len(rows)
                and count == done["assistant_tokens_per_epoch"] == h["tokens"]
                and math.isclose(loss, h["loss"]),
                (name, e),
            )
        check(len(done["history"]) == c["epochs"], name)
        check(
            sha(folder / "model/adapter_model.safetensors") == done["history"][-1]["sha256"],
            "Adapter changed " + name,
        )
        steps[name] = total
    return steps
