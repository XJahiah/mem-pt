"""mem-pt command-line interface. No network, GPUs or writes on import."""

import argparse
import json
from src.utils.io import ROOT, CONFIG, config, check, load, run_dir


def parser():
    p = argparse.ArgumentParser(description="GSM8K memory and LoRA experiments")
    sub = p.add_subparsers(dest="action", required=True)
    sub.add_parser("history", help="Show archived evaluation summaries")
    sub.add_parser("verify", help="Offline regression checks").add_argument(
        "--full", action="store_true"
    )
    sub.add_parser("audit", help="Re-score all 239136 archived training outputs")
    sub.add_parser("clean", help="Reproduce reviewed Bank splits in a temporary directory")
    sub.add_parser("report", help="Build the offline viewer").add_argument("extra", nargs="*")
    for command in ("memory", "group", "generate"):
        s = sub.add_parser(command, help="Preview prompts, or use --send to call the teacher")
        s.add_argument("name", help="New teacher_<label> run")
        s.add_argument("--select", help="One task ID or group ID")
        s.add_argument("--send", action="store_true", help="Send billable API requests")
    s = sub.add_parser("rollout", help="GPU generation on a new split")
    s.add_argument("name")
    s.add_argument("split", choices=("train", "test"))
    for command in ("plan", "prepare"):
        s = sub.add_parser(command)
        s.add_argument("file", nargs="?", default="configs/sft.yaml")
        s.add_argument("--name-only", action="store_true")
    for command in ("train", "evaluate"):
        sub.add_parser(command, help="GPU job for a prepared experiment").add_argument("name")
    return p


def main(args):
    cmd = args.action
    if cmd == "history":
        return {
            n: load(run_dir(n) / "result.json")["correct"] for n in load(CONFIG / "history.json")
        }
    if cmd == "verify":
        from src.verify import verify

        return verify(args.full)
    if cmd == "audit":
        from src.cleaning.audit import audit

        return audit()
    if cmd == "clean":
        from src.cleaning.clean import replay

        return replay()
    if cmd == "report":
        from src.evaluation.compare import compare

        return compare(args.extra, ROOT / "reports")
    if cmd in ("memory", "group", "generate"):
        from src.memory.extract import teacher

        n = teacher(cmd, args.name, args.select, args.send)
        return {
            "prompts": n,
            "api_enabled": args.send,
            "output": str(run_dir(args.name) / "teacher"),
        }
    if cmd == "rollout":
        from src.rollout.generate import rollout

        return rollout(args.name, args.split)
    if cmd in ("plan", "prepare"):
        from src.sft.prepare_dataset import prepare

        name, info = prepare(args.file, dry_run=cmd == "plan")
        if args.name_only:
            print(name)
            return
        return dict(name=name, **info)
    if cmd == "train":
        from src.sft.train_lora import main as train

        return train(args.name)
    if cmd == "evaluate":
        from src.evaluation.evaluate import evaluate

        return evaluate(args.name)


if __name__ == "__main__":
    check(__debug__, "Run without -O")
    result = main(parser().parse_args())
    if result is not None:
        print(json.dumps(result, indent=2, ensure_ascii=False))
