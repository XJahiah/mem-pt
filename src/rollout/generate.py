"""Resumable single-GPU generation shared by training rollouts and GSM8K evaluation."""

from collections import Counter
from src.rollout.score import norm, parse, extract
from src.rollout.split_bank import group
from src.utils.io import DATA, lines, config, save, write, check, sha, jsonl, run_dir
from src.utils.model import messages, base_path


def score_output(answer, question):
    text = answer.text
    gold = norm(question["answer"].rsplit("####", 1)[-1].strip())
    pred, method = extract(text)
    return dict(
        text=text,
        finish=answer.finish_reason,
        tokens=len(answer.token_ids),
        pred=pred,
        method=method,
        correct=pred == gold,
        gold=gold,
        original_correct=parse(text)[0] == gold,
    )


def batches(folder, split, spec, settings, adapter=None):
    from vllm import LLM, SamplingParams

    source = DATA / "raw" / (split + ".jsonl")
    rows = lines(source)
    train = split == "train"
    n, size = settings["n"], settings["batch_size"]
    check(n == 32 if train else (n == 1 and settings["temperature"] == 0), "Wrong protocol")
    output = folder / split
    digest = None
    extra, request = {}, {}
    if adapter:
        from vllm.lora.request import LoRARequest

        digest = sha(folder / "model/adapter_model.safetensors")
        check(digest == adapter["history"][-1]["sha256"], "Changed weights")
        extra = dict(enable_lora=True, max_loras=1, max_lora_rank=adapter["config"]["rank"])
        request["lora_request"] = LoRARequest("student", 1, str(folder / "model"))
    save(
        folder / f"{split}-protocol.json",
        dict(model=spec, settings=settings, adapter=digest, input_sha256=sha(source)),
    )
    pending = [
        (i, output / f"{i:05d}.jsonl")
        for i in range(0, len(rows), size)
        if not (output / f"{i:05d}.jsonl").exists()
    ]
    if pending:
        llm = LLM(
            model=str(base_path(spec)),
            dtype="bfloat16",
            max_model_len=settings["max_model_len"],
            gpu_memory_utilization=0.85,
            max_num_seqs=512 if train else 256,
            seed=settings["seed"],
            generation_config="vllm",
            enforce_eager=True,
            **extra,
        )
        tokenizer = llm.get_tokenizer()
        sampling = {
            k: settings[k]
            for k in ("n", "temperature", "top_p", "top_k", "max_tokens", "stop_token_ids")
        }
        for start, dest in pending:
            prompts = [
                tokenizer.apply_chat_template(
                    messages(q["question"]), tokenize=False, add_generation_prompt=True
                )
                for q in rows[start : start + size]
            ]
            params = (
                [
                    SamplingParams(seed=settings["seed"] + i * n, **sampling)
                    for i in range(start, start + len(prompts))
                ]
                if train
                else SamplingParams(**sampling)
            )
            results = llm.generate(prompts, params, use_tqdm=False, **request)
            check(len(results) == len(prompts), "Incomplete batch")
            batch = []
            for i, result in enumerate(results, start):
                answers = [
                    score_output(a, rows[i]) for a in sorted(result.outputs, key=lambda v: v.index)
                ]
                check(len(answers) == n, i)
                batch.append(
                    dict(id=i, outputs=answers)
                    if not adapter
                    else dict(id=i, adapter=digest, **answers[0])
                )
            write(dest, jsonl(batch))
            print(split, start + len(batch), "/", len(rows), flush=True)
    if train:
        summary = Counter()
        table = ["id,correct,n,accuracy,percent_group"]
        count = 0
        for file in sorted(output.glob("*.jsonl")):
            for q in lines(file):
                check(q["id"] == count and len(q["outputs"]) == n, count)
                hits = sum(r["correct"] for r in q["outputs"])
                summary[group(hits, n)] += 1
                table.append(f'{count},{hits},{n},{hits/n},"{group(hits,n)}"')
                count += 1
        check(count == len(rows), count)
        write(folder / "train_questions.csv", "\n".join(table) + "\n")
        save(
            folder / "train_summary.json",
            dict(questions=count, total=n * count, groups=dict(summary)),
        )


def rollout(name, split):
    import fcntl

    check(name.startswith("rollout_"), "Use rollout_<name> to keep new rollouts isolated")
    folder = run_dir(name, new=True)
    if not folder.exists():
        folder.mkdir(parents=True)
        write(folder / ".managed", "mem-pt-v1\n")
    settings = config("rollout" if split == "train" else "evaluation")
    with (folder / f"{split}.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        batches(folder, split, config("model"), settings)
        if split == "test":
            from src.evaluation.evaluate import score

            _, result = score(folder / "test")
            save(folder / "result.json", result)
