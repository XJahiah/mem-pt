"""Build the five-item teacher request using the approved contrast-pair prompt."""

from src.utils.io import config
from src.utils.openai_client import object_of, many
from src.generation.quality_check import KINDS


def make_body(gid, prompt):
    cfg = config("generation")
    string = {"type": "string"}
    item = object_of(
        kind=dict(type="string", enum=KINDS),
        question=string,
        answer=string,
        covers=many(dict(type="integer")),
        audit=string,
    )
    schema = object_of(group_id=dict(type="string", enum=[gid]), items=many(item), issue=string)
    name = "g15_preview" if gid == "G15" else "bank1_exercises"
    return dict(
        model=cfg["model"],
        input=prompt,
        reasoning={"effort": cfg["effort"]},
        store=False,
        stream=True,
        max_output_tokens=cfg["max_output_tokens"],
        text={"format": dict(type="json_schema", name=name, strict=True, schema=schema)},
    )
