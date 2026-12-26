"""Paths, immutable experiment snapshots and UTF-8 files shared by all stages."""

import hashlib
import json
import os
import re
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]
SNAPSHOT = ROOT / "artifacts"
# Existing workspaces keep their original input and output directories.
# A fresh clone reads the portable data and writes new runs outside it.
PORTABLE = not (ROOT / "data/raw/train.jsonl").is_file() and (SNAPSHOT / "data").is_dir()
DATA = (SNAPSHOT if PORTABLE else ROOT) / "data"
RUNS = ROOT / "experiments"
CONFIG = ROOT / "configs"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    return json.loads(Path(path).read_bytes())


def config(name):
    # The bundled YAML 1.2 files use the JSON subset so offline verification needs no pip.
    path = Path(name)
    if not path.suffix:
        path = CONFIG / (str(name) + ".yaml")
    try:
        return load(path)
    except json.JSONDecodeError:
        try:
            import yaml
        except ImportError as exc:
            raise ValueError("Use JSON syntax or install PyYAML for block YAML") from exc
        return yaml.safe_load(path.read_text(encoding="utf8"))


def lines(path):
    with Path(path).open(encoding="utf-8-sig") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def jsonl(records):
    return "".join(
        json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n" for row in records
    ).encode()


def write(path, data, *, replace=False):
    """Write a complete file. Immutable by default, same-content retries are allowed."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, str):
        data = data.encode("utf8")
    if not replace and path.exists():
        check(path.read_bytes() == data, f"Existing file differs: {path}")
        return
    temp = path.with_name("." + path.name + "." + uuid4().hex)
    try:
        temp.write_bytes(data)
        if replace:
            temp.replace(path)
        else:
            os.link(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def save(path, obj, *, replace=False):
    write(
        path,
        json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2) + "\n",
        replace=replace,
    )


def run_dir(name, *, new=False):
    check(
        isinstance(name, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,69}", name),
        "Invalid experiment name",
    )
    dest = RUNS / name
    check(dest.resolve().parent == RUNS.resolve() and not dest.is_symlink(), "Unsafe path")
    if PORTABLE and not new and name in load(CONFIG / "history.json"):
        base = SNAPSHOT / "experiments"
        dest = base / name
        check(dest.resolve().parent == base.resolve() and not dest.is_symlink(), "Unsafe path")
    if new:
        check(
            name.casefold() not in {n.casefold() for n in load(CONFIG / "history.json")},
            "Choose a new name. Historical experiments are protected.",
        )
        check(not dest.exists() or (dest / ".managed").is_file(), "Unmanaged experiment")
    return dest
