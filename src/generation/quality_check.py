"""Validate coverage, numeric answers and the shared context of each contrast pair."""

import re
from src.utils.io import check as need

KINDS = ["foundation", "repair", "contrast_a", "contrast_b", "transfer"]


def format_errors(gid, ids, data):
    defects = []
    if data["group_id"] != gid or data.get("issue"):
        defects.append("group/issue: " + str(data.get("issue")))
    items = data["items"]
    if [r["kind"] for r in items] != KINDS:
        return defects + ["item count/order"]
    covered = set()
    for i in items:
        tag = i["kind"]
        if (
            not i["covers"]
            or not set(i["covers"]) <= set(ids)
            or len(i["covers"]) != len(set(i["covers"]))
        ):
            defects.append(tag + " covers")
        covered.update(i["covers"])
        if (
            not re.search(r"\n#### -?\d+(?:\.\d+)?$", i["answer"])
            or i["answer"].count("####") != 1
        ):
            defects.append(tag + " answer format")
        if any(not i[k].strip() for k in ("question", "answer", "audit")):
            defects.append(tag + " blank")
        if re.search(r"[\u4e00-\u9fff]", i["question"] + i["answer"]):
            defects.append(tag + " language")
    if covered != set(ids):
        defects.append("source coverage")
    a, b = items[2:4]
    if re.findall(r"\d+(?:\.\d+)?", a["question"]) != re.findall(r"\d+(?:\.\d+)?", b["question"]):
        defects.append("contrast numerals")
    if a["answer"].split("####")[-1].strip() == b["answer"].split("####")[-1].strip():
        defects.append("identical answers")
    return defects


def split_pair(a, b):
    # The smallest different range of whole words, extended one shared word for insertions.
    sa = list(re.finditer(r"\S+", a))
    sb = list(re.finditer(r"\S+", b))
    start = end = 0
    while start < min(len(sa), len(sb)) and sa[start][0] == sb[start][0]:
        start += 1
    while end < min(len(sa), len(sb)) - start and sa[-end - 1][0] == sb[-end - 1][0]:
        end += 1
    if start + end == min(len(sa), len(sb)):
        end -= 1

    def parts(s, t):
        i = t[start].start()
        j = t[len(t) - 1 - end].end()
        return [s[:i], s[i:j], s[j:]]

    aa = parts(a, sa)
    bb = parts(b, sb)
    need(aa[0] == bb[0] and aa[2] == bb[2] and aa[1] != bb[1], "Unmatched context")
    need(re.findall(r"\d+(?:[.,]\d+)*", a) == re.findall(r"\d+(?:[.,]\d+)*", b), "Changed digits")
    need(a.count("?") == b.count("?") == 1 and "?" in aa[2], "Final question")
    need(a.rsplit(". ", 1)[-1] == b.rsplit(". ", 1)[-1], "Different closing question")
    return [aa, bb]


def verify(group, data):
    gid = group["group_id"]
    errors = format_errors(gid, [m["task_id"] for m in group["members"]], data)
    need(not errors, (gid, errors))
    a, b = data["items"][2:4]
    split_pair(a["question"], b["question"])
    from decimal import Decimal

    need(
        Decimal(a["answer"].split("#### ")[-1]) != Decimal(b["answer"].split("#### ")[-1]),
        "Contrast pair has the same numerical answer",
    )
