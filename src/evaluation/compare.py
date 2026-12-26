"""Offline paired comparisons. Compute only from saved answers and frozen labels."""

import csv
import io
from itertools import combinations
from src.utils.io import ROOT, CONFIG, load, config, check, run_dir, write, save, sha
from src.evaluation.evaluate import score


def changes(a, b):
    gained = sum(not x["correct"] and y["correct"] for x, y in zip(a, b, strict=True))
    lost = sum(x["correct"] and not y["correct"] for x, y in zip(a, b, strict=True))
    return dict(
        gains=gained, losses=lost, net=gained - lost, delta_pp=100 * (gained - lost) / len(a)
    )


def compare(extra=(), output=None):
    names = load(CONFIG / "history.json") + list(extra)
    check(len(names) == len(set(names)), "Repeated experiment name")
    models, answers, pairs = {}, {}, {}
    for name in names:
        folder = run_dir(name)
        cfg = config(folder / "config.yaml")
        result = load(folder / "result.json")
        dig = result.get("adapter")
        n, lr = 0, None
        if dig:
            done = load(folder / "records/done.json")
            check(
                done["config"] == cfg["training"]
                and done["history"][-1]["sha256"]
                == sha(folder / "model/adapter_model.safetensors")
                == dig,
                name,
            )
            n, lr = done["dataset"]["n"], done["config"]["lr"]
        answers[name], summary = score(folder / "test", dig)
        check(
            all(
                summary[k] == result[k]
                for k in ("n", "correct", "accuracy", "original_hits", "missing", "truncated")
            ),
            name,
        )
        models[name] = dict(dataset=cfg["dataset"], train_n=n, lr=lr, **summary)
    for first, last in combinations(names, 2):
        delta = changes(answers[first], answers[last])
        check(delta["net"] == models[last]["correct"] - models[first]["correct"], last)
        pairs[first + "__" + last] = delta
    if output:
        from src.evaluation.visualize import render

        report = dict(models=models, paired=pairs)
        save(output / "metrics.json", report, replace=True)
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["experiment", *models[names[0]]])
        for name in names:
            writer.writerow([name, *models[name].values()])
        write(output / "experiments.csv", "\ufeff" + buf.getvalue(), replace=True)
        render(output, report, answers)
    return models
