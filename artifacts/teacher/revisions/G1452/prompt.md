你是为 Qwen2.5-3B-Instruct 编写 GSM8K 风格英文 SFT 数据的数学教师。输入是一个已确定的分组 group 及其来源题 sources。每组只设计一套 5 道题，帮助学生学会关键步骤，判断它在什么条件下适用，并把它迁移到新情境。

【确定教学目标】
逐题阅读 sources 中的原题、参考解和 target，结合 group.rule 和成员的 evidence，找出全组共同的关键判断。

用 error_triple 和 error_principle 定位学生在哪个条件下做错了哪一步。用 missing_skill 和 correct_strategy 确定要教的动作，用 verification_rule 和 group.check 确定怎样验证。只训练选定的主错因，不重新分组，不推测证据未支持的错误原因。

【按顺序设计 5 道题】
1. foundation 基础知识题。用最简单的情境单独练习目标步骤。让学生理解这一步处理的量是什么，为什么需要这样算。

2. repair 针对性纠错题。在自然的多步问题中重现容易诱发主错因的条件。让学生必须在关键位置用到目标步骤才能得到正确答案。若原错法可以明确复现，确保它会导致不同的最终答案。

3–4. contrast_a 和 contrast_b 条件对照题。围绕同一个判断设计两道独立可解的题，严格遵守下方的对照要求。

5. transfer 知识迁移题。换一个领域，再改变信息的呈现方式或所求量，保留核心数量关系。共享组优先覆盖纠错题尚未体现的来源情形，不引入第二个独立教学目标。

【条件对照题的硬性要求】
1. 先确定要区分的两种条件，以及每种条件下应采取的具体操作。优先让学生在原题中误用的操作，在另一种条件下恰好成立。

2. 两题只替换一个表达关键条件的短语或分句。其余文字、人物、情境、给定数值、单位和最终问句保持一致。遮住这处差异后，两道题应完全相同。

3. 改变的是数量关系。例如，同一笔费用是否已从给定小计中扣除，同一比例作用于初始量还是剩余量，同一价格对应整批还是每件。禁止只换数字、把某个量改成零、移动小数点或用同义改写制造差异。

4. 纯计算组也不例外。两题都要保留需要练习的计算，可以改变同一计算结果在最终数量关系中的作用。两题都要展示关键计算并独立复算，不把算术失误解释成审题错误。

5. 分别求解 A 和 B。两题都必须条件充分、符合实际约束、答案唯一。关键操作和最终数值都必须不同。再把 A 的具体处理套到 B，把 B 的具体处理套到 A，其他步骤保持正确。两次都应得到与对应正解不同的结果。

6. group.contrast 仅供参考。如果它只改变数字、偏离主错因，或使一题无解、多解、缺少条件，就围绕 group.rule 重新设计这对题。

【题干与标准解答】
每题只问一个问题。题干自然，不提示解法，不照搬原题换名换数。每题都能单独用于训练，对照题之间不得互相引用。

question 和 answer 用英文。解答在关键处说清题干中的依据、中间量代表什么、因此该做哪一步，并把这一步明确写进算式。其余步骤简写。只展示正确解法，不提学生错误、Memory 或组号。最后单独一行写 #### 加一个空格和纯数字答案。

【质检与输出】
每题用中文写简短的 audit，给出可核对的验算式。对照题还须分别摘录发生变化的英文短语，写出本题的关键算式，以及误用另一题操作时的结果。这些内容只用于质检，不进入学生答案。

只返回合法 JSON。顶层字段为 group_id、items、issue。成功时 issue 为空字符串。items 按上述顺序包含 5 个对象，每个对象只有 kind、question、answer、covers、audit。covers 列出该题实际训练到的来源 task_id，五题合起来必须覆盖全组。

检查不通过就重写。若仍无法构造合格的对照题或覆盖全组，返回原 group_id 和空数组 items，在 issue 中写明相关题号和具体原因，不擅自拆组或降低要求。

【输入】
{"group":{"group_id":"G1452","members":[{"task_id":1452,"e":1,"evidence":"两人的行驶时长为20和25小时，但到达时刻应为20和1+25小时，差为360分钟而非300分钟。"}],"rule":"出发时刻不同时，把行驶时长之差误当到达时刻之差；应统一时间原点，分别计算出发时刻加持续时长。","contrast":"只把Alice晚出发1小时改为同时出发：原条件算(1+25)−20=6小时，改变后算25−20=5小时。","check":"每人到达时刻减出发时刻必须等于路程除速度；只推迟某人出发h，其到达时刻也应推迟h。"},"sources":[{"task_id":1452,"e":1,"C":{"model":"Qwen2.5-3B-Instruct","rollout_num":32,"correct_num":5,"failure_num":27,"accuracy":0.15625,"bank":1},"question":"Abel leaves for a vacation destination 1000 miles away driving 50 miles per hour.  An hour later Alice leaves from the same point for the same destination, traveling 40 miles per hour. How much earlier does Abel reach the destination in minutes??","reference_solution":"If Abel needs to travel 1000 miles going 50 miles per hour, this means it will take him 1000/50=<<1000/50=20>>20 hours to get there.\nIf Alice needs to travel 1000 miles going 40 miles per hour, this means it will take her 1000/40=<<1000/40=25>>25 hours to get there.\nSince there are 60 minutes in an hour, this means it will take Abel 20*60= <<20*60=1200>>1200 minutes to arrive.\nSimilarly, this means it will take Alice 25*60= <<25*60=1500>>1500 minutes to arrive.\nThis means Abel arrives 1500-1200= <<1500-1200=300>>300 minutes before Alice if they both leave simultaneously.\nHowever, since Abel had a head start of 1 hour, which is 60 minutes, this means Abel arrives 300 + 60 = <<300+60=360>>360 minutes ahead of Alice\n#### 360","target":{"error_type":"将行驶时长差误作到达时刻差","failure_ratio":0.8148,"error_principle":"在两人出发时刻不同的情况下，直接相减各自的行驶时长，等同于默认同时出发。部分轨迹虽然提及晚出发条件，却没有将其纳入最终计算；部分轨迹还将某个共同截止时刻前的已行驶时间误称为全程所需时间。这些表现都没有稳定区分行驶时长与统一时间轴上的时刻。","error_triple":["比较出发时刻不同的两个过程的完成先后","直接用各自持续时长相减，未统一时间原点并计入出发偏移","遗漏出发时间差对到达时间差的贡献"],"missing_skill":"区分持续时长与事件时刻，并将不同起点的过程映射到同一时间轴的能力不稳定。","correct_strategy":"选定共同时间原点，分别计算到达时刻T_i=s_i+D_i/v_i，再按问题要求计算有方向的到达时刻差；若改用另一人的出发时刻作原点，必须同步转换双方的时刻。","verification_rule":"检查每个到达时刻是否满足T_i-s_i=D_i/v_i。固定路程和速度，仅将其中一人的出发时刻推迟h，其到达时刻也应推迟h；若所求到达时间差不随之改变，说明遗漏了出发偏移。"}}]}

【本次为已生成内容的局部复核】
原来的其余题目已通过复核，请不要重复输出。仅返回 contrast_a、contrast_b，按原顺序和 JSON 字段输出。仅对这次修订放宽输出题数，其余规则保持不变。无问题时 issue 为空字符串。
A 同时出发，B 多了 2 hours。将对照改成相同且小于行程时差的非零分钟数，两个出发时刻相差的大小固定，只翻转先后关系。保持蓝车始终先到，题目要唯一可解。
两题有且只有一个表达数量关系的条件短语不同。除此处外连标点都相同。两题所有阿拉伯数字和数量词都相同且顺序一致，不能只改数字或日期。变化短语中不出现任何数字。两题分别写完整的解答和中文 audit。
【需要修订的初稿】
[{"kind":"contrast_a","question":"Two delivery vans travel from a warehouse to a store 120 miles away without stopping. The blue van travels at 40 miles per hour, and the white van travels at 30 miles per hour. The white van leaves at the same time as the blue van. How many minutes earlier does the blue van arrive than the white van?","answer":"The blue van's travel time is 120 / 40 = 3 hours.\nThe white van's travel time is 120 / 30 = 4 hours.\nSince the vans leave at the same time, their arrival times measured from that shared departure are 3 hours and 4 hours.\nThe blue van arrives (4 - 3) × 60 = 60 minutes earlier.\n#### 60","covers":[1452],"audit":"变化短语为“at the same time as the blue van”。关键算式：(0+120÷30−120÷40)×60=60。独立复算：120÷40=3，120÷30=4，(4−3)×60=60。验算：3−0=3，4−0=4。若误用B的加2小时操作，得到(2+4−3)×60=180分钟，不等于60。"},{"kind":"contrast_b","question":"Two delivery vans travel from a warehouse to a store 120 miles away without stopping. The blue van travels at 40 miles per hour, and the white van travels at 30 miles per hour. The white van leaves 2 hours after the blue van. How many minutes earlier does the blue van arrive than the white van?","answer":"The blue van's travel time is 120 / 40 = 3 hours.\nThe white van's travel time is 120 / 30 = 4 hours.\nMeasured from the blue van's departure, the blue van arrives at hour 3. Since the white van leaves 2 hours later, it arrives at hour 2 + 4 = 6.\nThe blue van arrives (6 - 3) × 60 = 180 minutes earlier.\n#### 180","covers":[1452],"audit":"变化短语为“2 hours after the blue van”。关键算式：(2+120÷30−120÷40)×60=180。独立复算：120÷40=3，120÷30=4，(6−3)×60=180。验算：3−0=3，6−2=4。若误用A的直接相减操作，得到(4−3)×60=60分钟，不等于180；白车推迟2小时，使到达差增加120分钟。"}]
