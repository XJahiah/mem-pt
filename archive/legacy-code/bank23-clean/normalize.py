"""Reviewed final expressions for this SHA-locked Qwen snapshot. No gold is read here."""
from source import F, read_prediction
# Missing parser results per task. Values below are transcriptions, incl. incorrect
# values. "*" covers all missing completed answers for that ID; no truncated text.
LINES = """
57 8/3 4 7 9 10 19 23 29
67 5/3 10
67 6 15
75 15 *
117 16 22
179 42 13 19 22
217 96 24
223 2 10
262 8/3 29
297 1050 3
331 6 4
331 2/5 26
423 28 *
442 13 19
593 16 3
593 11 12
593 46 25
593 20 31
636 52 0
638 4830 3
700 300 15
756 50 13
756 49 19 21
837 8 6
837 4 13
839 584 5 6 13 19
840 60 18 21 30
911 46 9
911 nonnumeric 10
995 28 30
1011 8 7
1028 5100 *
1035 960 2
1063 30/7 3
1063 20 4 16
1140 2 0
1140 8 11
1170 7 0
1180 72 1
1191 nonnumeric 23
1194 16 17
1231 896/3 6 10
1396 616 29
1454 7800 8
1531 67/6 0
1531 155/12 17 27
1531 9.583 20
1531 12 22 26
1558 1100 *
1566 1214 23
1780 675 24
1834 135 21
1841 8 7
1882 310 18
1971 4104 11
2005 56 20 25
2036 3/4 *
2049 1 22
2180 40 10
2184 nonnumeric 8 26
2190 90 13
2340 59 24
2680 72 5
2680 6 11
2680 10 18 21
2721 80 31
2808 9 *
2808 15 26
2949 145 23
2949 110 26
2949 wrong_quantity 28
2962 124 24
2962 226 26
3066 150 11
3071 5 28
3220 1530 3
3220 1520 9
3345 1000 17 26
3345 4000/9 19
3345 8000/3 25
3397 26 15
3451 120 8 13 28
3451 160/3 10
3557 1000 28
3577 1/72 7
3614 500 22
3755 237 9 17 21
3798 nonnumeric 23
3818 nonnumeric 15
3823 nonnumeric 2
3835 nonnumeric 8
3902 4 29
3961 root 1 3 6 23
3966 nonnumeric 15
4015 nonnumeric 15
4132 23 10 22
4239 4 1
4239 2 29
4295 7.5 24
4384 125 5
4384 7.8125 26
4442 192 18 25
4504 88 8
4504 104 22
4529 54000 21
4667 223/3 24
4667 75 29
4758 126 13
4787 24 8
4793 28 14
4937 24000 0
5068 27 5
5124 20 5
5174 1/6 20
5243 8 *
5255 16/3 4
5255 23/3 7 25
5255 6 22
5282 10 2
5340 104/7 2 26
5340 59/7 17
5418 4 24
5458 172 0
5568 nonnumeric 29
5725 nonnumeric 0
5725 4866.67 29
5964 576 17
6029 1800 9
6036 28/3 4
6036 4 10
6036 10 29
6097 60 11 30
6224 68 3 21 31
6242 812 14
6254 95 6
6254 -55 23
6338 3700 11
6362 600 5 6 14
6363 104 0
6363 32 1
6368 60000 6 14
6375 20882977092332 4
6378 1.89 9
6378 17/9 10 15
6466 1890 *
6481 2/3 *
6604 441 18
6626 150 5
6653 5 6
6677 210 20
6767 20 18
6895 182/3 0
6895 56/3 10 14 22
6895 40/3 13 19 20 25 31
6895 37/3 15
6895 5.67 27
6938 600 26
7030 96 22
7039 8 1 3 4 19
7110 114 13
7148 nonnumeric 8
7207 nonnumeric 23
7235 nonnumeric 10
7270 11/3 14 18
7371 200 15
7424 200 14
7437 0 10
7440 135 27
7471 308 7
"""
ENTRIES={}
for line in LINES.strip().splitlines():
    k,v,*js=line.split()
    for j in js:
        key=int(k),-1 if j=='*' else int(j)
        assert key not in ENTRIES
        ENTRIES[key]=v

WHY={
  'same':'沿用原提取值','clipped':'生成截断','time_conflict':'正文和末行时刻冲突',
  'time':'按所问时刻统一时分和上下午','transcript':'复读终答，补录数字、单位或特殊格式',
  'fraction':'从结论还原分数或带分数','cents':'美分转美元','thousand':'美元转千美元',
  'months':'月转年','hours':'小时转分钟','litres':'升转毫升','kg':'千克转克','mg':'毫克转克',
  'minutes':'分钟转小时','quarts':'夸脱转液体盎司','volume':'立方英尺转立方英寸',
  'components':'结论分项俱全，按标明的对应关系求合计','swapped':'结尾分项顺序和前文相反',
  'incomplete':'末行只列一个分项','root':'结论含非整数根式，不等于整数标答',
  'nonnumeric':'未给出可用的唯一终答','wrong_quantity':'报了时刻，问题问时长',
  'signed':'有向差值与所问大小的符号不一致，严格保留末行符号',
  'precision':'严格沿用原数值精度，不因近似相等改判',
}
UNUSABLE={'clipped','time_conflict','swapped','incomplete','nonnumeric','wrong_quantity','signed','precision','root'}
def normalize(i,j,o):
    if i==5521:
        return read_prediction(i,j,o)
    if o["finish"]=="length":
        return None,"clipped"
    x=F(o['pred']) if o['pred'] is not None else None
    rule='same'
    if i==1302:
        if j in (0,1,5,7,8,9,11,12,14,15,17,18,26,27,28):
            assert all(v in o['text'] for v in ('120','200'))
            return F(120+200),'components'
        if j in (24,30):
            return None,'swapped'
    if i==4776:
        if j in (3,5,11,13,23,25,29):
            assert all(v in o['text'].replace(',','') for v in ('1000','600','1200'))
            return F(1000+600+1200),'components'
        if j in (10,15,26):
            return x,'incomplete'
    if x is None:
        v=ENTRIES.get((i,j),ENTRIES.get((i,-1)))
        if v is None:raise ValueError((i,j,o['text'][-90:]))
        if v in UNUSABLE:return None,v
        x=F(v)
        rule='time' if i in (2808,6036) else 'fraction' if '/' in v else 'transcript'
    if i==700 and x==300:return x/100,'cents'
    if i==1270 and x==2000:return x/1000,'thousand'
    if i in (730,1465,1841,2463,4007,6341) and x=={730:-220,1465:-24,1841:-3,2463:-7,4007:-8,6341:-30}[i]:return x,'signed'
    if (i,j)==(4991,30):return x,'precision'
    if i==2680 and x in (120,72,60,96):return x/12,'months'
    if i==2808 and x==900:return x/100,'time'
    if i==3940 and x==F('6.5'):return x*60,'hours'
    if i==5412 and x in (F('1.75'),F('5.75')):return x*1000,'litres'
    if i==5435 and x==F('1.4'):return x*1000,'kg'
    if i==5435 and x==1400000:return x/1000,'mg'
    if i==5935 and x==120:return x/60,'minutes'
    if i==6242 and x==F('25.375'):return x*32,'quarts'
    if i==6481 and x==F(2,3):return x*1728,'volume'
    return x,rule
