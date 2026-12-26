from pathlib import Path
import json, csv, hashlib, re, sys, collections
from fractions import Fraction as F
P=Path(__file__).resolve().parent
root=P.parent
sys.path[:0]=[str(root),str(root/"bank1-audit")]
from audit import fmt
from audit_test import extract
from answers import terminal,read_prediction
def read(file):
    return [json.loads(l) for l in file.read_bytes().splitlines() if l.strip()]
def csvrows(file):
    with file.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def load():
    assert sha(P/'raw.jsonl')=="4922f9306fd5cbb8bfa831d2db03998add7a7a72fcb702d5298c0302dc5934fd"
    prev=json.loads((root/"bank1-clean"/"summary.json").read_bytes())
    for f,h in prev["input_sha256"].items():
        assert sha(root/f)==h
    train=read(root/'train.jsonl')
    score={int(x["id"]):int(x["correct"]) for x in csvrows(root/'gsm8k32-results'/'train_questions.csv')}
    old={x["id"]:x for x in read(root/"bank1-clean"/"banks"/"bank3.jsonl")}
    assert set(old)=={5521}
    raw={x["id"]:x["outputs"] for x in read(P/"raw.jsonl")}
    assert set(raw)=={i for i in score if 8<=score[i]<24} and len(raw)==584
    raw[5521]=next(x["outputs"] for x in read(root/"bank1-audit"/"raw.jsonl") if x["id"]==5521)
    score[5521]=old[5521]["correct"]
    assert score[5521]==21
    raw=dict(sorted(raw.items()))
    gold={i:F(train[i]["answer"].split("####")[-1].strip().replace(",","")) for i in raw}
    return train,raw,score,gold
if __name__=='__main__':
    train,raw,score,gold=load()
    for i,outs in raw.items():
        if i in list(raw)[int(sys.argv[1]):int(sys.argv[2])]:
            print(i,fmt(gold[i])," ".join(train[i]['question'].split()))
