"""Reproduce the Bank 1 audit from the project directory with python -B bank1-audit/audit.py."""
from pathlib import Path
import csv
import hashlib
import json
import sys
from collections import Counter
from decimal import Decimal
from fractions import Fraction as F

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
from audit_test import extract
from run import group
from answers import read_prediction, REASONS

def load_jsonl(path):
    with path.open(encoding='utf-8-sig') as f:
        return [json.loads(line) for line in f]

def read_csv(path, delimiter=','):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f, delimiter=delimiter))

def save_csv(name, rows):
    with (HERE/name).open('w', encoding='utf-8-sig', newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def fmt(x):
    if x is None:
        return ''
    if isinstance(x, F):
        den=x.denominator
        for v in [2,5]:
            while den%v==0:
                den//=v
        if den!=1 or x.denominator > 10**20:
            return str(x)
        x=Decimal(x.numerator)/Decimal(x.denominator)
    return format(Decimal(x),'f')

def b(c):
    return 'B'+str(min(4,c//8+1))

def check_changes():
    # Recompute each proposed correction directly from the quantities in the question.
    return {
        108:14*(4*F('1.5')+5*(F('1.5')+F('5.5'))), 167:2*60*F('1.6')*50*2,
        228:200*F('0.6')-200*F('0.4')/2, 356:(25-1)*2+4*4,
        424:(10-F(9,10))*F(3,4)*1000, 474:30*F(3,5)*F(2,3),
        1052:F(79+5,2)-(35-23), 1081:500+500*F(4,5)*F(7,5),
        1593:(20-12)*F(5,4)+7, 2338:10*2+5, 2620:36-36//3-36//4-7+7*7,
        2673:sum(10+30*n for n in range(3)), 2770:5*10+10*2+6*3+10*2,
        2867:9+9/F(2,3)*(1+F(4,3)), 2882:(1-F(3,8)-F(5,8))*4,
        2937:F(8*15,2)*(1+F('0.4')), 3263:(2+3*4)*F(8,7)/4,
        3363:2*(3+2*3+(2*3-3)+3+1), 3529:50*(1-F('.4')-F('.34')),
        3715:F(5*30,6)*3+F(7*30,3)*2-12*10, 3822:45-30-F(30-5,5),
        3995:F(48*72,6), 4099:720*F(30,10), 4100:F(26-2,4-1),
        4105:14+7+4*14, 4235:60*2**4+400-100, 4428:(40*2+40*4+40)*3,
        4694:1000-400-600*F('.4')*(1+F(3,4)), 4796:20*(5+1),
        4943:F(200*12*10,40), 5436:(5-1)*5+30, 5598:F(60*16,5),
        5782:100+50+2*50+80, 5936:2*9*100-400, 6409:2*(20+10)*3,
        6768:F(20+6,2), 7182:(20-5)/F('1.5'), 7401:7000*F(3,4)+5000*F(4,5)+3000*F(1,2),
        7444:7*(2*5+2*5), 7457:88, 7472:(30+30*F(3,4))/2+15,
    }

def audit():
    assert __debug__, 'Assertions must be enabled'
    files=[ROOT/'train.jsonl',ROOT/'gsm8k32-results'/'train_questions.csv',HERE/'raw.jsonl',HERE/'review.psv',HERE/'answers.py']
    hashes={path.name:hashlib.sha256(path.read_bytes()).hexdigest() for path in files}
    if hashes['raw.jsonl']!='99fdeca691e55f5c72cb97d227c3cc0fca4a74f73525bf6e6f8e1141e5fb8e56':
        raise ValueError('Rollout order or data changed. Do not apply snapshot-specific adjudications.')
    assert hashes['train.jsonl']=='17f347dc51477c50d4efb83959dbb7c56297aba886e5544ee2aaed3024813465'
    questions=load_jsonl(files[0])
    initial=read_csv(files[1])
    assert len(initial)==len(questions)==7473
    for k,r in enumerate(initial):
        n=int(r['correct'])
        assert int(r['id'])==k and int(r['n'])==32 and float(r['accuracy'])==n/32
        assert group(n)==r['percent_group']
    ids={int(x['id']) for x in initial if int(x['correct'])<8}
    raw=load_jsonl(files[2])
    review=read_csv(files[3],'|')
    notes={int(row['id']):row for row in review}
    assert {x['id'] for x in raw}==ids==set(notes)
    assert len(ids)==len(raw)==len(review)==222
    proposed=check_changes()
    records, details, clean=[],[],[]
    for item in raw:
        i=item['id']
        question=questions[i]
        outputs=item['outputs']
        assert len(outputs)==32
        gold=F(question['answer'].rsplit('####',1)[-1].strip().replace(',',''))
        confirmed=notes[i]['value']!='?'
        new=F(notes[i]['value']) if confirmed else None
        assert (i in proposed)==(confirmed and new!=gold)
        if i in proposed:
            assert proposed[i]==new
        count=Counter()
        pos,neg,omit=[],[],[]
        for j,o in enumerate(outputs):
            pred,method=extract(o['text'])
            assert (pred,method)==(o['pred'],o['method'])
            prev=pred is not None and F(pred)==gold
            assert prev==o['correct']
            x,why=read_prediction(i,j,o)
            aligned=x==gold
            ok=(x==new) if confirmed else None
            count['old']+=prev
            count['aligned']+=aligned
            count['missing']+=pred is None
            count['clipped']+=o['finish']=='length'
            count['unparsed']+=x is None
            if confirmed:
                count['new']+=ok
                count['gain']+=ok and not prev
                count['loss']+=prev and not ok
            eligible=confirmed and why not in ('clipped','time_conflict','nonnumeric','incomplete','swapped','multiple')
            (omit if not eligible else pos if ok else neg).append(j)
            details.append(dict(id=i,output_index=j,finish=o['finish'],old_pred=fmt(pred),
                old_method=method,old_gold=fmt(gold),old_correct=int(prev),normalized=fmt(x),
                audit_rule=why,note=REASONS[why],original_gold_rescored=int(aligned),
                revised_gold=fmt(new),revised_correct=int(ok) if confirmed else '',
                changed=int(ok!=prev) if confirmed else '',tail=o['text'].strip()[-280:]))
        assert count['old']==int(initial[i]['correct'])
        assert count['aligned']>=count['old']
        assert count['new']==count['old']+count['gain']-count['loss'] if confirmed else not count['new']
        assert len(omit)+len(pos)+len(neg)==32
        dest=b(count['new']) if confirmed else 'hold'
        if dest=='B1':
            assert new==gold and count['new']==len(pos)<8
            clean.append(dict(id=i,question=question['question'],gold=fmt(new),
                correct=count['new'],n=32,accuracy=count['new']/32,
                correct_indices=pos,wrong_indices=neg,excluded_indices=omit))
        records.append(dict(id=i,destination=dest,review='hold' if not confirmed else 'fix' if new!=gold else 'keep',
            original_gold=fmt(gold),revised_gold=fmt(new),original_correct=count['old'],
            normalization_only=count['aligned'],revised_correct=count['new'] if confirmed else '',
            original_accuracy=count['old']/32,revised_accuracy=count['new']/32 if confirmed else '',
            wrong_to_right=count['gain'] if confirmed else '',right_to_wrong=count['loss'] if confirmed else '',
            original_missing=count['missing'],truncated=count['clipped'],no_scalar=count['unparsed'],
            reason=notes[i]['reason'],question=question['question'],original_solution=question['answer']))
    records.sort(key=lambda r:r['id'])
    assert len(details)==7104
    confirmed=[r for r in records if r['destination']!='hold']
    hold=[r for r in records if r['destination']=='hold']
    moved=[r for r in confirmed if r['destination']!='B1']
    keep=[r for r in confirmed if r['destination']=='B1']
    assert len(keep)==len(clean)
    assert len(moved)+len(keep)+len(hold)==222
    def tally(rows,field):
        return dict(sorted(Counter(r[field] for r in rows).items()))
    zeros=[r for r in records if r['original_correct']==0]
    stats=dict(
        n=len(records),answers=len(details),original_zero=len(zeros),original_correct=sum(r['original_correct'] for r in records),
        original_missing=sum(r['original_missing'] for r in records),
        clipped=sum(r['truncated'] for r in records),
        no_scalar=sum(r['no_scalar'] for r in records),
        original_zero_destinations=tally(zeros,'destination'),
        destinations=tally(records,'destination'),
        by_review=tally(records,'review'),
        normalization_only_destinations=dict(Counter(b(r['normalization_only']) for r in records)),
        would_cross_but_held=[r['id'] for r in hold if r['normalization_only']>=8],
        migrated=len(moved),migrated_reason=tally(moved,'review'),
        confirmed_n=len(confirmed),confirmed_correct_before=sum(r['original_correct'] for r in confirmed),
        confirmed_correct_after=sum(r['revised_correct'] for r in confirmed),
        wrong_to_right=sum(r['wrong_to_right'] for r in confirmed),
        right_to_wrong=sum(r['right_to_wrong'] for r in confirmed),
        confirmed_changed_questions=sum(r['revised_correct']!=r['original_correct'] for r in confirmed),
        clean_histogram=tally(keep,'revised_correct'),clean_answers=len(clean)*32,
        clean_correct=sum(len(r['correct_indices']) for r in clean),
        clean_wrong_candidates=sum(len(r['wrong_indices']) for r in clean),
        clean_excluded=sum(len(r['excluded_indices']) for r in clean),
        clean_zeros=[r['id'] for r in keep if r['revised_correct']==0],
        clean_truncated=sum(r['truncated'] for r in keep),
        clean_near_cutoff=[r['id'] for r in keep if r['revised_correct']==7],
        clean_unstable_if_clipped_correct=[r['id'] for r in keep if r['revised_correct']+r['truncated']>=8],
        rules=tally(details,'audit_rule'),sha256=hashes)
    assert stats['confirmed_correct_after']-stats['confirmed_correct_before']==stats['wrong_to_right']-stats['right_to_wrong']
    assert stats['clean_correct']+stats['clean_wrong_candidates']+stats['clean_excluded']==stats['clean_answers']
    for name,rows in [('questions.csv',records),('rollouts.csv',details),('hold.csv',hold),
                      ('moved.csv',moved),('bank1_candidates.csv',keep)]:
        save_csv(name,rows)
    (HERE/'bank1_candidates.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in clean),encoding='utf-8')
    (HERE/'summary.json').write_text(json.dumps(stats,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps(stats,indent=2))
    return stats,records,details

if __name__=='__main__':
    audit()
