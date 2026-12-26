"""Build the four-way Bank 1 clean split. Run with python -B bank1-clean/clean.py."""
import ast
import csv
import hashlib
import json
import operator
import re
import sys
from collections import Counter
from pathlib import Path
from fractions import Fraction as F

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent
SOURCE = ROOT / 'bank1-audit'
sys.path[:0] = [str(SOURCE), str(ROOT)]
from audit import load_jsonl, read_csv, fmt, check_changes
from audit_test import extract
from answers import read_prediction, REASONS
from run import group

if not __debug__:
    raise RuntimeError("Run with assertions enabled.")

def exact(expression):
    """Evaluate the short arithmetic checks in decisions.psv as exact fractions."""
    ops = {ast.Add:operator.add, ast.Sub:operator.sub, ast.Mult:operator.mul,
           ast.Div:operator.truediv, ast.Pow:operator.pow}
    def walk(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return F(ast.get_source_segment(expression, node))
        if isinstance(node, ast.BinOp) and type(node.op) in ops:
            left, right = walk(node.left), walk(node.right)
            if isinstance(node.op, ast.Pow):
                assert right.denominator == 1 and 0 <= right <= 12
                right = int(right)
            return ops[type(node.op)](left, right)
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='max' and not node.keywords:
            return max(walk(arg) for arg in node.args)
        raise ValueError(expression)
    return walk(ast.parse(expression, mode='eval').body)

def save(name, rows):
    f = OUT / name
    f.parent.mkdir(exist_ok=True, parents=True)
    if f.suffix == '.jsonl':
        f.write_text(''.join(json.dumps(row, ensure_ascii=False)+'\n' for row in rows),encoding='utf-8')
    elif f.suffix == '.csv':
        with f.open('w',newline='',encoding='utf-8-sig') as fp:
            writer = csv.DictWriter(fp,fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    else:
        f.write_text(json.dumps(rows,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')

def index(rows):
    mapping = {int(x['id']):x for x in rows}
    assert len(rows)==len(mapping)
    return mapping

def bucket(c):
    return min(4, c//8+1)

def prepare():
    paths = [ROOT/'train.jsonl', ROOT/'gsm8k32-results/train_questions.csv',
             SOURCE/'raw.jsonl', SOURCE/'review.psv', OUT/'decisions.psv',
             SOURCE/'answers.py', SOURCE/'audit.py',ROOT/'run.py',ROOT/'audit_test.py',OUT/'clean.py']
    hashes = {str(p.relative_to(ROOT).as_posix()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    assert hashes['train.jsonl']=='17f347dc51477c50d4efb83959dbb7c56297aba886e5544ee2aaed3024813465'
    assert hashes['bank1-audit/raw.jsonl']=='99fdeca691e55f5c72cb97d227c3cc0fca4a74f73525bf6e6f8e1141e5fb8e56' 
    train = load_jsonl(paths[0])
    initial = index(read_csv(paths[1]))
    assert len(initial)==len(train)==7473
    ids = {i for i,r in initial.items() if int(r['correct'])<8}
    raw = index(load_jsonl(paths[2]))
    previous = index(read_csv(paths[3],'|'))
    current = index(read_csv(paths[4],'|'))
    old_fixes = check_changes()
    old_hold = {i for i,r in previous.items() if r['value']=='?'}
    assert ids==set(previous)==set(raw) and len(ids)==222
    assert set(current)==ids-old_hold-set(old_fixes)
    assert len(old_hold)==80 and len(old_fixes)==41
    return train,initial,raw,previous,current,old_fixes,hashes

def clean():
    train, initial, raw, previous, current, old_fixes, hashes = prepare()
    banks = {i:[] for i in range(1,5)}
    evidence, decisions, scores, pool = [], [], [], []
    arithmetic_checks=0
    for i, item in sorted(raw.items()):
        q, old, manual = train[i], previous[i], current.get(i, {})
        out = item['outputs']
        assert len(out)==int(initial[i]['n'])==32
        assert initial[i]['percent_group']==group(0)
        gold=F(q['answer'].rsplit('####',1)[-1].strip().replace(',',''))
        expression=manual.get('expression','')
        diagnosis=None
        if i in old_fixes:
            action,reason = 'drop',old['reason']
            diagnosis=F(old_fixes[i])
            assert diagnosis==F(old['value'])!=gold
        elif old['value']=='?':
            action,reason='hold',old['reason']
        else:
            assert F(old['value'])==gold
            action,reason = manual['action'],manual['note']
            if action!='hold':
                diagnosis=exact(expression)
                assert (diagnosis!=gold)==(action=='drop'), (i,diagnosis,gold)
        assert action in ('drop','hold','retain','rescore')
        allowed=action in ('retain','rescore')
        if allowed:
            for left, right in re.findall(r'<<([^=<>]+)=([^<>]+)>>', q['answer']):
                assert exact(left.strip())==F(right.strip()), (i,left,right)
                arithmetic_checks+=1
        # Additional checks for thresholds, packing and optimization problems.
        if i==6169:
            assert next(k for k in range(1,10) if 3*2**(k-1)>=F('26.3'))==gold
        if i==7240:
            assert next(w for w in range(1,200) if 80+w<2*w)==gold
        if i==803:
            best=sum(min(3*k+max(0,n-5*k) for k in range(5)) for n in (11,14))
            assert best==diagnosis<gold
        if i==6714:
            assert max(15*k+(20 if k>=2 else 10)*(10-k) for k in range(11))==gold
        if i==668:
            assert gold*3*2*4==8*10*12
        if i==3515:
            assert gold==2400*3==1800*4
            # In any shorter time even the sum of both workers' maximum rates falls short.
            assert (gold-1)*(F(1,3)+F(1,4))<2400+1800
        jstar=int(manual['index']) if action=='retain' else None
        changes=[]
        groups={k:[] for k in ('correct_final','verified_error','other_wrong_final','unusable')}
        traces=[]
        original=0
        for j,o in enumerate(out):
            pred,method=extract(o['text'])
            assert (pred,method)==(o['pred'],o['method'])
            before=pred is not None and F(pred)==gold
            assert before==o['correct']
            original+=before
            score={'id':i,'output_index':j,'action':action,'finish':o['finish'],
                   'original_pred':fmt(pred),'original_method':method,'original_correct':int(before),
                   'normalized_pred':'','rule':'','rule_note':'','clean_correct':'','changed':'',
                   'status':'excluded_wrong_reference' if action=='drop' else 'held'}
            if allowed:
                x,rule=read_prediction(i,j,o)
                # No corrected label is ever used to score an eligible task.
                hit=x==gold
                if before!=hit:
                    changes.append(j)
                if hit:
                    status='correct_final'
                elif rule in {'clipped','nonnumeric','multiple','swapped','incomplete','time_conflict'}:
                    status='unusable'
                elif j==jstar:
                    assert x is not None and x==F(manual['prediction']) and o['finish']=='stop', (i,j,x)
                    status='verified_error'
                else:
                    status='other_wrong_final'
                groups[status].append(j)
                score.update(normalized_pred=fmt(x),rule=rule,rule_note=REASONS[rule],
                             clean_correct=int(hit),changed=int(hit!=before),status=status)
                traces.append(dict(output_index=j,text=o['text'],finish=o['finish'],tokens=o['tokens'],
                                   pred=fmt(x) if x is not None else None,correct=hit,rule=rule,status=status))
            scores.append(score)
        assert original==int(initial[i]['correct']) and original<8
        count=len(groups['correct_final']) if allowed else None
        bank=bucket(count) if allowed else None
        if allowed:
            assert bank==1 if action=='retain' else bank>1 and len(changes)>0
            assert sorted(j for fields in groups.values() for j in fields)==list(range(32))
            assert len(groups['verified_error'])==int(bank==1)
            record=dict(id=i,question=q['question'],gold=fmt(gold),bank=bank,n=32,correct=count,
                        accuracy=count/32,percent_group=group(count),**{k+'_indices':v for k,v in groups.items()})
            banks[bank].append(record)
            pool.append(dict(id=i,bank=bank,outputs=traces))
            if bank==1:
                t=traces[jstar]
                assert t['status']=='verified_error' and not t['correct']
                evidence.append(dict(id=i,bank=1,question=q['question'],gold=fmt(gold),n=32,correct=count,
                                     accuracy=count/32,reference_expression=expression,
                                     output_index=jstar,model_answer=t['pred'],model_response=t['text'],
                                     review_note=reason))
        decisions.append(dict(id=i,action=action,destination=bank if allowed else '',
              source_gold=fmt(gold),original_correct=original,clean_correct=count if allowed else '',
              clean_accuracy=count/32 if allowed else '',changed_outputs=len(changes) if allowed else '',
              change_indices=','.join(map(str,changes)),new_hold=int(i in current and action=='hold'),
              diagnostic_value=fmt(diagnosis) if action=='drop' else '',example_index=manual.get('index',''),
              example_pred=manual.get('prediction',''),reason=reason,reference_check=expression,
              question=q['question'],source_solution=q['answer']))
    ids={i for i in raw}
    partitions={a:{r['id'] for r in decisions if r['action']==a} for a in ('drop','hold','rescore','retain')}
    assert set.union(*partitions.values())==ids
    assert sum(map(len,partitions.values()))==len(ids)==222
    assert len(scores)==len({(v['id'],v['output_index']) for v in scores})==7104
    assert set(index(evidence))==partitions['retain']==set(index(banks[1]))
    assert set(index(pool))==partitions['retain']|partitions['rescore']
    assert set(old_fixes)|{399,803}==partitions['drop']
    assert {167,228,474}.issubset(partitions['drop'])
    assert index(banks[1])[6737]['correct']==0
    assert index(banks[1])[3433]['correct']==7 and index(banks[1])[3433]['correct_final_indices'].count(16)==1
    assert all(r['source_gold']==fmt(F(train[r['id']]['answer'].split('####')[-1].strip().replace(',',''))) for r in decisions)
    b1_scores=[r for r in scores if r['action']=='retain']
    changed=[r for r in decisions if r['changed_outputs'] not in ('',0)]
    summary={
      'source':{'questions':len(raw),'answers':len(scores),'n':32,'zero':sum(d['original_correct']==0 for d in decisions)},
      'counts':{a:len(v) for a,v in partitions.items()},
      'reference_equations_checked':arithmetic_checks,
      'new_holds':[d['id'] for d in decisions if d['new_hold']],
      'banks':{k:len(v) for k,v in banks.items()},
      'original_zero_by_action':dict(Counter(d['action'] for d in decisions if d['original_correct']==0)),
      'correctness_changes':{'questions':len(changed),'answers':sum(r['changed_outputs'] for r in changed),
                             'ids':[d['id'] for d in changed]},
      'bank1':{'answers':len(b1_scores),'histogram':dict(sorted(Counter(r['correct'] for r in banks[1]).items())),
               'zero_ids':[r['id'] for r in banks[1] if r['correct']==0],
               'statuses':dict(Counter(r['status'] for r in b1_scores)),
               'truncated':sum(r['finish']=='length' for r in b1_scores),
               'if_all_truncations_correct_crossing':[r['id'] for r in banks[1] if r['correct']+sum(o['finish']=='length' for o in raw[r['id']]['outputs'])>=8]},
      'input_sha256':hashes}
    save('review/questions.csv',decisions)
    save('review/rollouts.csv',scores)
    for a in partitions:
        save('review/'+a+'.csv',[d for d in decisions if d['action']==a])
    save('review/score_changes.csv',changed)
    save('review/eligible_rollouts.jsonl',pool)
    for k,rows in banks.items():
        save(f'banks/bank{k}.jsonl',rows)
    save('memory_input.jsonl',evidence)
    save('summary.json',summary)
    print(json.dumps({k:v for k,v in summary.items() if k!='input_sha256'},indent=2))
    return summary

if __name__=='__main__':
    clean()
