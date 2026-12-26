"""Replay one greedy output per held-out question, independent of saved correctness flags."""

import os
from statistics import mean
from src.utils.io import DATA, lines, check, load, save, sha
from src.rollout.score import extract, norm, parse


def score(path, adapter=None):
    questions = lines(DATA / "raw/test.jsonl")
    values = []
    for file in sorted(path.glob("*.jsonl")):
        for row in lines(file):
            i = row["id"]
            check(i == len(values), (file, i))
            if adapter is None:
                (row,) = row["outputs"]
            else:
                check(row["adapter"] == adapter, "Mixed adapters")
            gold = norm(questions[i]["answer"].rsplit("####", 1)[-1].strip())
            pred, method = extract(row["text"])
            if adapter:
                check(
                    (row["gold"], row["pred"], row["correct"], row["method"])
                    == (gold, pred, pred == gold, method),
                    f"Scoring drift on {i}",
                )
            values.append(
                dict(
                    id=i,
                    gold=gold,
                    pred=pred,
                    correct=gold == pred,
                    method=method,
                    original_correct=parse(row["text"])[0] == gold,
                    finish=row["finish"],
                    text=row["text"],
                    tokens=row["tokens"],
                )
            )
    n = len(questions)
    check(n == len(values) == 1319, "Incomplete test set")
    hits = sum(r["correct"] for r in values)
    return values, dict(
        n=n,
        correct=hits,
        accuracy=hits / n,
        original_hits=sum(r["original_correct"] for r in values),
        missing=sum(r["pred"] is None for r in values),
        truncated=sum(r["finish"] == "length" for r in values),
        mean_tokens=mean(r["tokens"] for r in values),
    )


def evaluate(name):
    import fcntl
    from src.sft.prepare_dataset import inputs
    from src.rollout.generate import batches

    folder, cfg, meta = inputs(name)
    with (folder / "eval.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        done = load(folder / "records/done.json")
        check(done["config"] == cfg and done["dataset"] == meta["dataset"], "Training mismatch")
        batches(folder, "test", meta["model"], meta["evaluation"], done)
        digest = sha(folder / "model/adapter_model.safetensors")
        values, summary = score(folder / "test", digest)
        baseline, _ = score(DATA / "rollouts/test")
        summary.update(
            adapter=digest,
            epoch=cfg["epochs"],
            greedy=True,
            job=os.getenv("SLURM_JOB_ID"),
            gains=sum(not a["correct"] and b["correct"] for a, b in zip(baseline, values)),
            losses=sum(a["correct"] and not b["correct"] for a, b in zip(baseline, values)),
        )
        if not (folder / "result.json").exists():
            save(folder / "result.json", summary)
        return summary
