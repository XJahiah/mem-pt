import csv, json, re, sys, os, time
from pathlib import Path
from collections import Counter
from decimal import Decimal

MODEL="../mem-pt2/assets/base_model"
NUM=r'[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?'
def norm(x):
    return str(Decimal(x.replace(',','')).normalize()) if x else None

def parse(s):
    for method,pattern in [
        ('hash',r'####\s*\$?('+NUM+r')\s*[.$]?'),
        ('box',r'\\boxed\{\s*\$?('+NUM+r')\s*\}\s*[.$]?'),
        ('answer',r'(?:final answer|answer)\s*(?:is|:)\s*\$?('+NUM+r')\s*[.$]?')]:
        m=re.search(pattern+r'\s*\Z',s.strip().replace('**',''),re.I)
        if m: return norm(m[1]),method
    return None,'missing'

def data(split):
    rows=list(map(json.loads,Path(split+'.jsonl').read_text().splitlines()))
    assert len(rows)==dict(train=7473,test=1319)[split]
    for r in rows:
        gold=r['answer'].split('####')[-1].strip()
        assert re.fullmatch(NUM,gold) and r['question'].strip()
        r['gold']=norm(gold)
    return rows

def group(c):
    return ['[0,25)','[25,50)','[50,75)','[75,100]'][min(c//8,3)]

def score(split, text):
    if split=='train':
        from audit_test import extract
        return extract(text)
    return parse(text)

def atomic(p,s):
    tmp=p.with_suffix('.tmp')
    tmp.write_text(s)
    tmp.replace(p)

def report(split):
    rows=data(split)
    n=32 if split=='train' else 1
    counts=Counter()
    stats=[]
    for path in sorted(Path(split).glob('*.jsonl')):
        for line in path.open():
            r=json.loads(line)
            i=r['id']
            assert (not stats or i>stats[-1][0]) and 0<=i<len(rows) and len(r['outputs'])==n
            c=0
            for o in r['outputs']:
                pred,method=score(split,o['text'])
                ok=pred==rows[i]['gold']
                c+=ok
                counts['strict']+=ok and method=='hash'
                counts['missing']+=pred is None
                counts['truncated']+=o['finish']=='length'
            stats.append([i,c,n,c/n,group(c) if n==32 else ''])
    with open(split+'_questions.csv','w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['id','correct','n','accuracy','percent_group'])
        w.writerows(stats)
    total=len(stats)*n
    correct=sum(r[1] for r in stats)
    result=dict(questions=len(stats),complete=len(stats)==len(rows),total=total,
        correct=correct,accuracy=correct/total if total else None,
        strict_accuracy=counts['strict']/total if total else None,
        missing=counts['missing'],truncated=counts['truncated'],
        histogram=dict(sorted(Counter(r[1] for r in stats).items())))
    if n==32:
        freq=Counter(r[-1] for r in stats)
        result['groups']={group(i):freq[group(i)] for i in (0,8,16,24)}
    print(result,flush=True)
    atomic(Path(split+'_summary.json'),json.dumps(result,indent=2))
    return result

def snapshot(split):
    import fcntl
    with open(split+'.report.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        return report(split)

def run(split):
    import fcntl
    from vllm import LLM, SamplingParams
    rows=data(split)
    Path(split).mkdir(exist_ok=True)
    train=split=='train'
    n=32 if train else 1
    size=32 if train else 256
    starts=range(0,len(rows),size)
    if all((Path(split)/f'{s:05d}.jsonl').exists() for s in starts):
        assert snapshot(split)['complete']
        return
    llm=LLM(model=MODEL,dtype='bfloat16',max_model_len=2048,
            gpu_memory_utilization=.85,max_num_seqs=512 if train else 256,seed=42,
            generation_config='vllm',enforce_eager=True)
    tok=llm.get_tokenizer()
    settings=dict(n=n,temperature=.7 if train else 0.,
        top_p=.95 if train else 1.,top_k=-1,max_tokens=1024,
        stop_token_ids=[151645,151643])
    def batches():
        for start in starts:
            dest=Path(split)/f'{start:05d}.jsonl'
            if dest.exists(): continue
            with dest.with_suffix('.lock').open('a') as lock:
                try:
                    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                except BlockingIOError:
                    continue
                if not dest.exists():
                    yield start
    # Leave time to finish the last batch and publish the saved scores.
    end=int(os.getenv('SLURM_JOB_END_TIME','0'))
    first=True
    longest=60.
    for start in batches():
        if train and end and time.time()+longest+75>=end:
            print('Checkpoint before Slurm deadline',flush=True)
            break
        tic=time.time()
        dest=Path(split)/f'{start:05d}.jsonl'
        if dest.exists(): continue
        prompts=[]
        for r in rows[start:start+size]:
            q='Solve the following math problem step by step.\n\nProblem:\n'+r['question']+'\n\nShow your calculations clearly. End your response with the final numerical answer on a separate line in the following format:\n#### <answer>'
            prompts.append(tok.apply_chat_template([dict(role='system',content='You are a helpful assistant.'),dict(role='user',content=q)],tokenize=False,add_generation_prompt=True))
        params=([SamplingParams(seed=42+i*n,**settings)
                 for i in range(start,start+len(prompts))] if train
                else SamplingParams(**settings))
        results=llm.generate(prompts,params,use_tqdm=False)
        assert len(results)==len(prompts)
        lines=[]
        for i,r in enumerate(results,start):
            outputs=[]
            for o in sorted(r.outputs,key=lambda o:o.index):
                pred,method=score(split,o.text)
                outputs.append(dict(text=o.text,finish=o.finish_reason,pred=pred,
                    method=method,correct=pred==rows[i]['gold'],tokens=len(o.token_ids)))
            assert len(outputs)==n
            lines.append(json.dumps(dict(id=i,outputs=outputs)))
        atomic(dest,'\n'.join(lines)+'\n')
        duration=time.time()-tic
        longest=max(duration,longest)
        print(split,start,len(lines),n,'seconds',round(duration,2),flush=True)
        if first:
            first=False
            pilot=snapshot(split)
            assert pilot['missing']<.2*pilot['total'] and pilot['accuracy']>0
    result=snapshot(split)
    if not train: assert result['complete']

if __name__=='__main__':
    if sys.argv[1]=='check':
        assert parse('#### $1,200.0')==('1.2E+3','hash')
        assert parse('#### 1/2')[0] is None
        assert parse('#### -23.')==('-23','hash')
        assert parse('x=33')[0] is None
        assert parse(r'\boxed{25}')[0]==norm('25')
        print(Counter(group(i) for i in range(33)))
        for split in ['train','test']: print(split,len(data(split)))
    elif sys.argv[1]=='report': report(sys.argv[2])
    elif sys.argv[1]=='train':
        summary=Path('train_summary.json')
        if not summary.exists() or not json.loads(summary.read_text())['complete']:
            run('train')
        else:
            print('train already complete')
    else:
        import fcntl
        split=sys.argv[1]
        assert split in ('train','test')
        with open(split+'.lock','a') as lock:
            try:
                fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                sys.exit(print(split,'already running, skipping duplicate'))
            summary=Path(split+'_summary.json')
            if summary.exists() and json.loads(summary.read_text())['complete']:
                print(split,'already complete')
            else:
                run(split)
