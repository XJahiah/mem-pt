"""Shared base model and the exact prompt and assistant masks of the GSM8K runs."""

from pathlib import Path
from src.utils.io import sha, check, config


def base_path(model=None):
    spec = model or config("model")
    path = Path(spec["path"]).expanduser()
    check(sha(path / "config.json") == spec["config_sha256"], "Wrong model config")
    return path


def messages(q):
    text = (
        "Solve the following math problem step by step.\n\nProblem:\n"
        + q
        + "\n\nShow your calculations clearly. End your response with the final numerical answer on a separate line in the following format:\n#### <answer>"
    )
    return [
        dict(role="system", content="You are a helpful assistant."),
        dict(role="user", content=text),
    ]


def encode(tok, row, cfg):
    m = messages(row["question"])
    prompt = tok.apply_chat_template(m, tokenize=True, add_generation_prompt=True)
    full = tok.apply_chat_template(
        m + [dict(role="assistant", content=row["answer"])],
        tokenize=True,
        add_generation_prompt=False,
    )
    assert full[: len(prompt)] == prompt
    end = full.index(tok.eos_token_id, len(prompt))
    assert not tok.decode(full[end + 1 :]).strip()
    answer = full[len(prompt) : end]
    assert tok.decode(answer, clean_up_tokenization_spaces=False) == row["answer"] and answer
    full = full[: end + 1]
    assert len(full) <= cfg["max_length"]
    return full, [-100] * len(prompt) + full[len(prompt) :]
