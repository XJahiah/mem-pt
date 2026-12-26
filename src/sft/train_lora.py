"""Single-GPU Qwen PEFT training. One fresh process per experiment."""

import sys
import random
import math
import time
import os
import hashlib
import json
from src.sft.prepare_dataset import inputs, schedule
from src.utils.io import sha, save, check
from src.utils.model import base_path, encode
import torch
import transformers
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    get_cosine_schedule_with_warmup,
    set_seed,
)

if os.environ.get("MEMPT_PEFT_RUNTIME"):
    sys.path.append(os.environ["MEMPT_PEFT_RUNTIME"])
import peft
from peft import LoraConfig, get_peft_model
from safetensors.torch import load_file


def collate(batch, pad):
    width = max(len(a) for a, b in batch)

    def tensor(row, fill):
        return torch.tensor(
            [x[row] + [fill] * (width - len(x[row])) for x in batch], device="cuda"
        )

    ids = tensor(0, pad)
    return dict(input_ids=ids, attention_mask=ids.ne(pad).long(), labels=tensor(1, -100))


def _train(name):
    check(__debug__, "Run Python without -O")
    folder, c, meta = inputs(name)
    BASE = base_path(meta["model"])
    rows = [json.loads(line) for line in (folder / "train.jsonl").read_bytes().splitlines()]
    dest = folder / "records"
    dest.mkdir(exist_ok=True)
    check(not (dest / "done.json").exists(), "Training already complete")
    check(
        torch.cuda.is_bf16_supported() and torch.cuda.device_count() == 1, "Expected one BF16 GPU"
    )
    set_seed(c["seed"])
    tok = AutoTokenizer.from_pretrained(BASE, local_files_only=True)
    data = [encode(tok, r, c) for r in rows]
    targets = sum(y != -100 for ids, labels in data for y in labels)
    lengths = [len(ids) for ids, labels in data]
    print(
        name,
        "dataset",
        len(rows),
        "max_length",
        max(lengths),
        "target_tokens",
        targets,
        flush=True,
    )
    model = AutoModelForCausalLM.from_pretrained(
        BASE, local_files_only=True, torch_dtype=torch.bfloat16, attn_implementation="sdpa"
    ).to("cuda")
    model.config.use_cache = False
    if c["gradient_checkpointing"]:
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
        model.enable_input_require_grads()
    adapter = LoraConfig(
        task_type="CAUSAL_LM",
        r=c["rank"],
        lora_alpha=c["lora_alpha"],
        lora_dropout=c["lora_dropout"],
        target_modules=c["targets"],
        bias="none",
    )
    model = get_peft_model(model, adapter)
    model.train()
    params = {k: v for k, v in model.named_parameters() if v.requires_grad}
    assert len(params) == model.config.num_hidden_layers * len(c["targets"]) * 2
    assert all(".lora_" in k and v.dtype == torch.float32 for k, v in params.items())
    model.print_trainable_parameters()
    digest = hashlib.sha256()
    for k, v in sorted(params.items()):
        digest.update(k.encode())
        digest.update(v.detach().cpu().numpy().tobytes())
    trainable = list(params.values())
    optim = torch.optim.AdamW(trainable, lr=c["lr"], weight_decay=c["weight_decay"], fused=True)
    bs = c["micro"] * c["accum"]
    per_epoch = math.ceil(len(rows) / bs)
    total, warm = schedule(len(rows), c)
    sched = get_cosine_schedule_with_warmup(optim, warm, total)
    setup = dict(
        experiment=name,
        slurm_job=os.environ.get("SLURM_JOB_ID"),
        model_path=str(BASE),
        model_config_sha256=sha(BASE / "config.json"),
        dataset=meta["dataset"],
        config=c,
        python=sys.version,
        torch=torch.__version__,
        peft=peft.__version__,
        transformers=transformers.__version__,
        device=torch.cuda.get_device_name(),
        init_sha256=digest.hexdigest(),
        trainable=sum(p.numel() for p in trainable),
        steps=total,
        warmup_steps=warm,
        max_length=max(lengths),
        assistant_tokens_per_epoch=targets,
    )
    check((total, warm) == (meta["steps"], meta["warmup_steps"]), "Scheduler mismatch")
    save(dest / "setup.json", setup, replace=True)
    print(name, "steps", total, "warmup", warm, "init", setup["init_sha256"], flush=True)
    start = time.monotonic()
    step = 0
    history = []
    elapsed = 0.0
    last = dest / "resume.pt"
    if not last.exists() and (dest / "steps.jsonl").exists():
        check(not (dest / "epoch-1").exists(), "Check incomplete checkpoint before restarting")
    if last.is_file():
        ck = torch.load(last, map_location="cpu", weights_only=True)
        assert ck["config"] == c and ck["data"] == setup["dataset"]
        with torch.no_grad():
            for key, value in params.items():
                value.copy_(ck["adapter"][key])
        optim.load_state_dict(ck["optimizer"])
        sched.load_state_dict(ck["scheduler"])
        torch.set_rng_state(ck["cpu_rng"])
        torch.cuda.set_rng_state(ck["cuda_rng"])
        step, history, elapsed = ck["step"], ck["history"], ck["elapsed"]
        step_log = (dest / "steps.jsonl").read_bytes().splitlines()[:step]
        assert len(step_log) == step and len(history) == step // per_epoch
        (dest / "steps.jsonl").write_bytes(b"\n".join(step_log) + b"\n")
        print("resuming", step, flush=True)
        del ck

    def save_progress():
        tmp = dest / "resume.tmp"
        torch.save(
            dict(
                config=c,
                data=setup["dataset"],
                step=step,
                history=history,
                elapsed=elapsed + time.monotonic() - start,
                adapter={key: p.detach().cpu() for key, p in params.items()},
                optimizer=optim.state_dict(),
                scheduler=sched.state_dict(),
                cpu_rng=torch.get_rng_state(),
                cuda_rng=torch.cuda.get_rng_state(),
            ),
            tmp,
        )
        tmp.replace(last)

    with (dest / "steps.jsonl").open("a" if step else "w") as stream:
        for epoch in range(1, c["epochs"] + 1):
            if epoch <= len(history):
                continue
            # One shuffle of all training IDs per epoch.
            rng = random.Random(c["seed"] + epoch - 1)
            order = sorted(range(len(rows)), key=lambda _: rng.random())
            save(dest / f"order-{epoch}.json", [rows[k]["uid"] for k in order])
            nll = 0.0
            observed = 0
            if step > (epoch - 1) * per_epoch:
                for line in step_log[(epoch - 1) * per_epoch :]:
                    x = json.loads(line)
                    nll += x["loss"] * x["tokens"]
                    observed += x["tokens"]
            for start_i in range(0, len(order), bs):
                if (epoch - 1) * per_epoch + start_i // bs < step:
                    continue
                batch = [data[k] for k in order[start_i : start_i + bs]]
                ntokens = sum(y != -100 for x, ys in batch for y in ys)
                optim.zero_grad(set_to_none=True)
                loss_sum = torch.zeros((), device="cuda")
                for m in range(0, len(batch), c["micro"]):
                    chunk = batch[m : m + c["micro"]]
                    n = sum(y != -100 for x, ys in chunk for y in ys)
                    with torch.autocast(device_type="cuda", dtype=torch.bfloat16):
                        loss = model(**collate(chunk, tok.pad_token_id), use_cache=False).loss
                    (loss * (n / ntokens)).backward()
                    loss_sum.add_(loss.detach() * n)
                norm = torch.nn.utils.clip_grad_norm_(
                    trainable, c["clip"], error_if_nonfinite=True
                )
                value = loss_sum.item()
                assert math.isfinite(value) and norm.item() > 0
                lr = optim.param_groups[0]["lr"]
                optim.step()
                sched.step()
                step += 1
                observed += ntokens
                nll += value
                point = dict(
                    experiment=name,
                    epoch=epoch,
                    step=step,
                    total=total,
                    examples=len(batch),
                    tokens=ntokens,
                    loss=value / ntokens,
                    epoch_mean=nll / observed,
                    lr=lr,
                    grad_norm=norm.item(),
                    seconds=round(elapsed + time.monotonic() - start, 2),
                    peak_GiB=round(torch.cuda.max_memory_allocated() / 2**30, 2),
                )
                stream.write(json.dumps(point) + "\n")
                stream.flush()
                if step <= 2 or step % 5 == 0 or step % per_epoch == 0:
                    print(json.dumps(point), flush=True)
                if step % 100 == 0 and step % per_epoch:
                    save_progress()
            assert observed == targets and step == epoch * per_epoch
            path = folder / "model" if epoch == c["epochs"] else dest / f"epoch-{epoch}"
            model.save_pretrained(path, safe_serialization=True, save_embedding_layers=False)
            f = path / "adapter_model.safetensors"
            state = load_file(f, device="cpu")
            assert len(state) == len(params) and all(
                torch.isfinite(v).all().item() for v in state.values()
            )
            assert any(v.abs().max().item() > 0 for k, v in state.items() if "lora_B" in k)
            history.append(
                dict(epoch=epoch, steps=step, loss=nll / observed, sha256=sha(f), tokens=observed)
            )
            print(name, "saved", path, history[-1], flush=True)
            if step < total:
                save_progress()
    assert step == total
    save(
        dest / "done.json",
        dict(**setup, history=history, train_seconds=elapsed + time.monotonic() - start),
    )


def main(name):
    import fcntl

    folder, _, _ = inputs(name)
    with (folder / "train.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        _train(name)


if __name__ == "__main__":
    main(sys.argv[1])
