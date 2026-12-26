"""Adjudication of specific output formats in the frozen Bank 1 snapshot only.

Indices are zero-based. This file records transcriptions from the responses,
independently of the reference label used later to score them.
"""
import re
from fractions import Fraction as F

# Short explicit final answers missed by the original parser. Includes wrong answers.
TRANSCRIPT = {
    (338,27):'1.8', (356,15):'68', (385,0):'5.8',
    (399,9):'20', (399,22):'40/3', (399,25):'24', (404,3):'7446',
    (997,5):'3.6667', (997,7):'22/3', (997,22):'3.6667',
    (997,27):'11/3', (997,31):'3.67', (1052,1):'40', (1486,7):'75',
    (1570,10):'8', (1570,14):'48', (1692,2):'112/3', (1692,8):'56/3',
    (1692,13):'112/3', (1776,4):'104', (1802,22):'207',
    (2278,18):'800', (2338,6):'25', (2356,22):'6', (2401,25):'120',
    (2551,10):'81', (2620,20):'57', (2620,24):'67', (2830,23):'8190',
    (2867,5):'30.5', (2867,18):'40.5', (2945,16):'34', (3433,16):'8',
    (3445,23):'7', (3734,17):'57', (3756,6):'-15', (3756,17):'-15',
    (3930,2):'10', (3995,1):'576', (4365,1):'200/3', (4365,11):'200/3',
    (4381,29):'6', (4437,31):'480', (4556,6):'2.1429', (4569,21):'520',
    (5134,25):'983', (5218,0):'14666.67', (5218,26):'14666.67',
    (5496,15):'11', (5718,31):'8', (5890,15):'160', (5890,23):'220',
    (5936,13):'1400', (6169,23):'4', (6672,28):'5', (6712,1):'8',
    (6714,2):'140', (6736,7):'27', (6979,7):'48', (7123,25):'149',
    (7131,17):'1855', (7304,6):'52',
}
CLOCK = {4108:'pm', 5521:'am', 5597:'pm', 7002:'am', 7323:'pm'}
REASONS = {
    'same':'沿用原提取结果', 'clipped':'达到长度上限，无完整终答',
    'transcript':'按回答明确给出的结论补录', 'fraction':'识别终答分数',
    'time':'识别时分并核对上午或下午', 'time_conflict':'正文和末行冲突，保留末行原判',
    'euro':'识别后缀欧元符号', 'cents':'美元换算为美分',
    'cable':'英尺换算为每段 25 英尺的段数', 'million':'百万美元换算为美元',
    'percent':'概率小数或分数换成百分数', 'hours':'一天的分数换成小时',
    'species':'分别列明两种动物的余量，按合计评分', 'swapped':'结论中对调了两种动物的数量',
    'incomplete':'终答只报一种动物的数量', 'root':'给出含根式的非整数结果，和参考整数不等',
    'nonnumeric':'无唯一有限数值终答', 'multiple':'多项结果，原题条件有争议',
}
def terminal(text):
    """Normalize only the final marked expression, never search the body for the gold."""
    s = re.sub(r"\\[()\[\]]|</?answer>|\\end\{answer>", "", text, flags=re.I).strip()
    s = re.sub(r"(####\s*)+$", "", s).strip()
    s = s.rsplit("####", 1)[-1].strip()
    if r"\boxed{" in s and s.endswith("}"):
        s = s.rsplit(r"\boxed{", 1)[-1][:-1].strip()
    s = re.sub(r"\\text\{([^{}]*)\}", r" \1", s)
    return re.sub(r"\\frac\{(-?\d+)\}\{(\d+)\}", r"\1/\2", s).strip()

def read_prediction(i, j, o):
    s, pred = o['text'], o['pred']
    x = F(pred) if pred is not None else None
    if o['finish']=='length':
        return None, 'clipped'
    if i == 191:
        # Reviewed both named species and the last pair. Single values don't suffice.
        if j in (8,13,26):
            return None, 'swapped'
        if j in (7,17):
            return x, 'incomplete'
        if j not in (4,10,19,27):
            assert '32' in s and '64' in s
            return F(32+64), 'species'
    if i == 218 and x == F('3.5'):
        assert re.search(r"\$|dollar", s, re.I) or all(v in s for v in ('0.05','0.25','0.10'))
        return x*100, 'cents'
    if i == 229 and x == 375:
        assert 'feet' in s[-200:].lower()
        return x/25, 'cable'
    if i == 402 and x == 192:
        assert 'million' in s[-200:].lower()
        return x*1000000, 'million'
    if (i,j)==(5521,7):
        return x, 'time_conflict'
    if (i,j) in TRANSCRIPT:
        assert x is None
        return F(TRANSCRIPT[i,j]), 'transcript'
    method = 'same'
    if x is None:
        v = terminal(s)
        if i in CLOCK:
            m = re.fullmatch(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)?",v,re.I)
            assert m, (i,j,v)
            hh, mm, suffix = int(m[1]),int(m[2] or 0),m[3]
            if not suffix:
                # Two bare 7:00 entries follow explicit 7:00 pm statements.
                assert re.search(rf"\b{hh}:{mm:02}\s*{CLOCK[i]}\b", s, re.I)
                suffix = CLOCK[i]
            assert 1 <= hh <= 12 and mm < 60
            # Express hours relative to the expected half-day to avoid accepting
            # the same hour on the wrong side of noon.
            offset = 12*(int(suffix.lower()=='pm')-int(CLOCK[i]=='pm'))
            return F(hh + offset) + F(mm,60), 'time'
        if i==6963:
            assert re.fullmatch(r"\d+€",v)
            return F(v[:-1]),'euro'
        if i==4365:
            return None,'multiple'
        if re.fullmatch(r"\d+/\d+",v):
            x,method = F(v),'fraction'
        elif i==868 and r'\sqrt' in v:
            return None, 'root'
        elif i in (399,997,4070,7240):
            return None, 'nonnumeric'
        else:
            raise ValueError((i,j,v[-150:]))
    if i in (4121,6272) and 0 < x < 1 and '%' not in terminal(s):
        return x*100,'percent'
    if i==3930 and 0 < x < 1:
        return x*24,'hours'
    return x,method
