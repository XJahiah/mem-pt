"""Shared OpenAI request and cache code. Dry runs never look up a key."""

import datetime as dt
import hashlib
import json
import os
import uuid
from urllib import request
from src.utils.io import save, load, check as need

URL = "https://api.openai.com/v1/responses"


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def encode(o):
    return json.dumps(o, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode(
        "utf-8"
    )


def sha(b):
    return hashlib.sha256(b).hexdigest()


def object_of(**keys):
    return dict(type="object", properties=keys, required=list(keys), additionalProperties=False)


def many(item):
    return dict(type="array", items=item)


def key():
    for name in ("OPENAI_API_KEY", "OPEN_API_KEY"):
        value = os.environ.get(name)
        if not value and os.name == "nt":
            import winreg

            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as env:
                    value = winreg.QueryValueEx(env, name)[0]
            except OSError:
                pass
        if value:
            value = value.strip().strip('"').strip("'")
            need(
                value.startswith("sk-")
                and value.isascii()
                and not any(c.isspace() for c in value),
                "Unexpected API credential format",
            )
            return value
    raise RuntimeError("Set OPENAI_API_KEY or OPEN_API_KEY")


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kw):
        return None


def submit(body, secret):
    wire = encode(body)
    req = request.Request(
        URL,
        data=wire,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
            "Authorization": "Bearer " + secret,
            "X-Client-Request-Id": str(uuid.uuid4()),
        },
    )
    start = now()
    with request.build_opener(NoRedirect).open(req, timeout=480) as stream:
        request_id = stream.headers.get("x-request-id")
        result = None
        parts = []
        if "application/json" in stream.headers.get("content-type", ""):
            result = json.load(stream)
        else:
            for line in stream:
                if not line.startswith(b"data:"):
                    continue
                s = line[5:].strip()
                if not s or s == b"[DONE]":
                    continue
                event = json.loads(s)
                kind = event.get("type")
                if kind == "response.output_text.delta":
                    parts.append(event["delta"])
                if kind in ("response.completed", "response.incomplete", "response.failed"):
                    result = event["response"]
                    break
                if kind == "error":
                    break
    need(result is not None, "No final event")
    text = "".join(
        c["text"]
        for p in result.get("output", [])
        if p.get("type") == "message"
        for c in p.get("content", [])
        if c.get("type") == "output_text"
    )
    return dict(
        started_utc=start,
        ended_utc=now(),
        model=result["model"],
        prompt_sha256=sha(body["input"].encode()),
        request_sha256=sha(wire),
        request_id=request_id,
        response_id=result.get("id"),
        status=result["status"],
        usage=result.get("usage"),
        incomplete_details=result.get("incomplete_details"),
        stream_match=not parts or text == "".join(parts),
        output_text=text,
    )


def completion(body, cache):
    if not cache.exists():
        result = submit(body, key())
        save(cache, result)
    result = load(cache)
    need(result["request_sha256"] == sha(encode(body)), "Request differs, choose a new run")
    need(
        result["status"] == "completed" and result["stream_match"],
        "Inspect response in " + str(cache),
    )
    return json.loads(result["output_text"])
