"""Build a read-only review of GSM8K training Bank 2/3. No inference or training."""
from checks import exact, audit_eq, manual
from normalize import normalize, UNUSABLE, WHY
from source import P, root, read, csvrows, sha, json, csv, fmt, extract, load, F, re
from run import group
from collections import Counter

if not __debug__:
    raise RuntimeError("Enable assertions to check the source and the split.")
synth=root/'bank1-sft-design'/'v2'/'sol-generation'/'bank1-sft.jsonl'
prev=root/'bank1-clean'
MODEL="Qwen2.5-3B-Instruct"
def bucket(hits):
    return min(4,1+hits//8)
def save(name,rows):
    f=P/name
    f.parent.mkdir(exist_ok=True,parents=True)
    if f.suffix=='.jsonl':
        with f.open('w',encoding='utf8',newline='\n') as stream:
            for row in rows:
                stream.write(json.dumps(row,ensure_ascii=False)+'\n')
    elif f.suffix=='.csv':
        with f.open('w',encoding='utf-8-sig',newline='') as stream:
            w=csv.DictWriter(stream,fieldnames=rows[0].keys())
            w.writeheader()
            w.writerows(rows)
    else:
        f.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def select(outputs):
    # Examples of wrong numeric finals only. Do not use the student's output as a target.
    pool=[a for a in outputs if a["status"]=="other_wrong_final"]
    counts=Counter(a['pred'] for a in pool)
    return min(pool,key=lambda a:(-counts[a['pred']],a['tokens'],a['output_index']))

def build():
    t,raw,score,gold=load()
    d=manual()
    ref={int(x['id']):int(x['correct']) for x in csvrows(root/'gsm8k32-results'/'train_questions.csv')}
    carry,=read(prev/'banks'/'bank3.jsonl')
    assert carry['id']==5521 and not read(prev/'banks'/'bank2.jsonl')
    flags={x["id"]:x for x in read(P/'qwen_flags.jsonl')}
    assert sha(P/'qwen_flags.jsonl')=='740a580243e5f31f2c98a27b01774edd8e52661cd2c0e828429a56d393c0928f'
    info=json.loads((P/'review_info.json').read_bytes())
    assert sorted(raw)==info['ids'] and set(raw)==set(flags)==set(d) and len(raw)==585
    assert all(x['model']==MODEL and 0<=x['index']<32 for x in flags.values())
    assert len(t)==len(ref)==7473 and t[5521]['question']==carry['question']
    assert all(len(outputs)==32 for outputs in raw.values())
    banks={k:[] for k in (2,3,4)}
    decisions,rollouts,pool,examples=[],[],[],[]
    checks=0
    for i,outs in raw.items():
        q=t[i]
        bank=bucket(score[i])
        expr,reason=d[i]
        what=('wrong_gold' if expr[0]=='!' else 'ambiguous' if expr=='?' else 'reference_steps'
              if expr[0]=='?' else 'sign_only' if expr[0]=='~' else 'eligible')
        allowed=what=='eligible'
        check=expr.lstrip('!?~')
        diagnostic=exact(check) if check else None
        if diagnostic is not None:
            assert (diagnostic!=gold[i])==(what=='wrong_gold'),(i,check,diagnostic,gold[i])
        else:
            assert what=='ambiguous'
        if allowed:
            assert diagnostic==gold[i] and not audit_eq(q),i
            n=len(re.findall(r'<<[^=<>]+=[^<>]+>>',q['answer']))
            assert q['answer'].count('<<')==n
            checks+=n
        else:
            assert reason
        if what=='sign_only':
            assert i==730 and Counter(normalize(i,j,o)[1] for j,o in enumerate(outs))=={'same':19,'signed':13}
        changes=[]
        traces=[]
        rows=[]
        base=0
        raw_score=0
        for j,o in enumerate(outs):
            pred,method=extract(o['text'])
            assert (pred,method)==(o['pred'],o['method'])
            raw_hit=pred is not None and F(pred)==gold[i]
            assert raw_hit==o['correct']
            raw_score+=raw_hit
            before=raw_hit if i!=5521 else j in carry['correct_final_indices']
            base+=before
            row=dict(id=i,output_index=j,source_bank=bank,disposition=what,finish=o['finish'],
                     raw_pred=fmt(pred),raw_method=method,raw_correct=int(raw_hit),input_correct=int(before),
                     normalized_pred='',rule='',rule_note='',clean_correct='',changed='',
                     status='excluded_wrong_reference' if what=='wrong_gold' else 'held')
            if allowed:
                x,rule=normalize(i,j,o)
                hit=x==gold[i]
                if hit!=before:
                    changes.append(j)
                status='correct_final' if hit else 'unusable' if rule in UNUSABLE else 'other_wrong_final'
                assert (x is not None or status=='unusable') and not (hit and rule in UNUSABLE)
                row.update(normalized_pred=fmt(x),rule=rule,rule_note=WHY[rule],clean_correct=int(hit),
                           changed=int(hit!=before),status=status)
                traces.append(dict(output_index=j,text=o['text'],finish=o['finish'],tokens=o['tokens'],
                                   pred=fmt(x) if x is not None else None,correct=hit,rule=rule,status=status))
            rows.append(row)
        assert raw_score==ref[i] and base==score[i] and bank in (2,3)
        count=dest=idx=example_pred=''
        if allowed:
            count=sum(a['correct'] for a in traces)
            dest=bucket(count)
            assert dest in banks and len(traces)==32
            action='retain' if dest==bank else 'rescore'
            if dest in (2,3):
                sample=select(traces)
                idx=sample['output_index']
                example_pred=sample['pred']
                assert F(example_pred)!=gold[i] and sample['finish']=='stop'
                sample['status']=rows[idx]['status']='review_example'
                examples.append(dict(id=i,bank=dest,question=q['question'],gold=fmt(gold[i]),correct=count,
                                     reference_expression=check,output_index=idx,model_answer=example_pred,
                                     model_response=sample['text']))
            groups={s+'_indices':[j for j,a in enumerate(traces) if a['status']==s] for s in
                    ['correct_final','review_example','other_wrong_final','unusable']}
            if i==5521:
                assert not changes and count==21 and groups['correct_final_indices']==carry['correct_final_indices']
            record=dict(id=i,question=q['question'],answer=q['answer'],gold=fmt(gold[i]),bank=dest,n=32,
                        correct=count,accuracy=count/32,percent_group=group(count),**groups)
            banks[dest].append(record)
            pool.append(dict(id=i,bank=dest,outputs=traces))
            notes=[]
            if reason:notes.append(reason)
            if changes:
                rules=list(dict.fromkeys(WHY[traces[j]['rule']] for j in changes))
                notes.append('、'.join(rules)+f'。答对次数从{base}变为{count}。')
            if idx!='':
                notes.append(f'复算为{fmt(gold[i])}，第{idx}号回答的终答为{example_pred}。')
            reason=''.join(notes)
        else:
            action='drop' if what=='wrong_gold' else 'hold'
        for row in rows:
            row.update(action=action,destination=dest)
        rollouts.extend(rows)
        decisions.append(dict(id=i,source_bank=bank,action=action,disposition=what,destination=dest,
                       source_gold=fmt(gold[i]),raw_correct=raw_score,original_correct=base,clean_correct=count,
                       clean_accuracy=count/32 if allowed else '',changed_outputs=len(changes) if allowed else '',
                       change_indices=' '.join(map(str,changes)),diagnostic_value=fmt(diagnostic) if action=='drop' else '',
                       example_index=idx,example_pred=example_pred,reason=reason,reference_check=check,
                       question=q['question'],source_solution=q['answer']))
    movements={}
    for b in (2,3):
        src=[q for q in decisions if q['source_bank']==b]
        movements[b]=dict(input=len(src),**{s:sum(q['disposition']==s for q in src) for s in
                          ['wrong_gold','ambiguous','reference_steps','sign_only']},
                          **{f'to_bank{k}':sum(q['destination']==k for q in src) for k in banks})
        assert len(src)==sum(movements[b].values())-movements[b]['input']
    changed=[q for q in decisions if q['changed_outputs']]
    keep=[q for q in decisions if q['destination'] in (2,3)]
    all_q=read(synth)+read(prev/'banks'/'bank1.jsonl')+banks[2]+banks[3]
    unique={re.sub(r'[^a-z0-9]','',q['question'].lower()) for q in all_q}
    assert len(unique)==len(all_q) and len(read(synth))==325 and len(read(prev/'banks'/'bank1.jsonl'))==76
    assert len(examples)==len(keep)
    assert len(rollouts)==len(raw)*32
    inputs=[root/'train.jsonl',root/'gsm8k32-results'/'train_questions.csv',root/'bank1-audit'/'raw.jsonl',
            prev/'banks'/'bank1.jsonl',prev/'banks'/'bank3.jsonl',prev/'summary.json',synth,
            *(P/k for k in ['decisions.txt','raw.jsonl','review_info.json','qwen_flags.jsonl','source.py','checks.py','normalize.py','clean.py'])]
    summary=dict(model=MODEL,source=dict(split='train',raw_bank2=205,raw_bank3=379,from_bank1=[5521],
                  questions=len(raw),n=32,answers=len(rollouts)),auxiliary_qwen_review=dict(
                  job=1200276,finish=dict(Counter(x['finish'] for x in flags.values())),used_as_label=False),
                  movement=movements,counts=dict(Counter(q['action'] for q in decisions)),
                  eligible=len(pool),reference_equations_checked=checks,
                  banks={k:len(v) for k,v in banks.items()},bank23=len(keep),
                  score_changes=dict(questions=len(changed),outputs=sum(q['changed_outputs'] for q in changed),
                  new_hits=sum(row['changed']==1 and row['clean_correct']==1 for row in rollouts),
                  lost_hits=sum(row['changed']==1 and row['clean_correct']==0 for row in rollouts)),
                  retained_statuses=dict(Counter(r['status'] for r in rollouts if r['destination'] in (2,3))),
                  truncation_sensitive_ids=[q['id'] for q in keep if
                  bucket(q['clean_correct']+sum(a['finish']=='length' for a in raw[q['id']]))!=q['destination']],
                  distinct_questions_after_text_normalization=len(unique),
                  planned_counts_only=dict(synthetic=325,bank1=76,experiment1=325+len(keep),experiment2=len(all_q)),
                  input_sha256={str(f.relative_to(root).as_posix()):sha(f) for f in inputs})
    for k,v in banks.items():save(f'banks/bank{k}.jsonl',v)
    save('review/questions.csv',decisions)
    save('review/rollouts.csv',rollouts)
    save('review/bank23.csv',keep)
    save('review/score_changes.csv',changed)
    for a in ['drop','hold','rescore','retain']:
        save(f'review/{a}.csv',[q for q in decisions if q['action']==a])
    save('review/eligible_rollouts.jsonl',pool)
    save('review/examples.jsonl',examples)
    save('summary.json',summary)
    print(json.dumps({k:v for k,v in summary.items() if k!='input_sha256'},indent=2))
if __name__=='__main__':build()
