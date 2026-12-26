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
{"group":{"group_id":"G7304","members":[{"task_id":7304,"e":3,"evidence":"前20天基础50与临时10同时流出，应扣20×60=1200，不能只扣临时200后再开始基础过程。"}],"rule":"基础过程贯穿全程且临时过程与之重叠时，把二者错误串行化；应按阶段累计所有有效过程，或用全程守恒直接求总历时。","contrast":"只改基础流出是否在前20天同时发生：全程发生时20+(2400−20×60)/50=44天；第20天后才开始时20+(2400−20×10)/50=64天。","check":"原题分段式2400=60×20+50×(T−20)须等价于全程式2400=50T+10×20，解出的T不再另加20。"},"sources":[{"task_id":7304,"e":3,"C":{"model":"Qwen2.5-3B-Instruct","rollout_num":32,"correct_num":4,"failure_num":28,"accuracy":0.125,"bank":1},"question":"Elmer has a pond that initially contained 2400 pollywogs, but these pollywogs matured into toads and left the pond at a constant rate of 50 pollywogs per day.  In addition, Elmer has a son named Melvin, who loves to catch pollywogs, remove them from the pond, and release them into a nearby stream.  For the first 20 days, Melvin caught 10 pollywogs per day and released them into the stream.  How many days did it take for all of the pollywogs to disappear from the pond?","reference_solution":"For the first 20 days, the combined rate of disappearance of pollywogs from the pond is 50+10=<<50+10=60>>60 pollywogs per day.\nDuring these first 20 days, the total number of pollywogs removed was 60*20=<<60*20=1200>>1200 pollywogs.\nThis means after 20 days there were 2400-1200=<<2400-1200=1200>>1200 pollywogs left in the pond.\nAt a disappearance rate of rate 50 pollywogs per day, it will take an additional 1200/50=<<1200/50=24>>24 days for the rest of the pollywogs to disappear from the pond.\nThus, overall, it will take 20+24=<<20+24=44>>44 days for all of the pollywogs to disappear from the pond.\n#### 44","target":{"error_type":"遗漏重叠时段的持续消耗","failure_ratio":0.4286,"error_principle":"将同时发生的基础消耗和临时移除错误串行化：把初始阶段的减少量仅记为临时移除量，再从阶段结束后计算基础消耗。另一种表现是先扣除临时移除总量，求得基础过程所需的总历时，却又把临时时段额外加上。","error_triple":["基础消耗贯穿全程，临时移除与其在初始阶段重叠","初始阶段只扣除临时移除，或把基础过程总历时误作额外历时","遗漏重叠时段的基础消耗，导致剩余量或总时间偏大"],"missing_skill":"并行过程的时间对齐、阶段存量完整核算及总历时与额外历时区分能力不稳定。","correct_strategy":"若采用分段法，每一阶段都累计该时段所有有效过程的消耗；若采用全程守恒法，设总历时为T、基础速率为a、临时速率为b、临时持续时间为h，在确认T大于h后使用N=aT+bh，求出的T已是总历时，不再加h。","verification_rule":"阶段末存量必须同时扣除基础消耗ah和临时移除bh。也可比较分段方程N=(a+b)h+a(T-h)与全程方程N=aT+bh，两者应给出相同总历时。"}}]}

【本次为已生成内容的局部复核】
原来的其余题目已通过复核，请不要重复输出。仅返回 contrast_a、contrast_b，按原顺序和 JSON 字段输出。仅对这次修订放宽输出题数，其余规则保持不变。无问题时 issue 为空字符串。
B 多写了一次 5。先在共同题干定义辅助泵的运行时段，再只改变主泵是在这个时段开始时还是结束时启动，不重复数值。保持原来两种答案。
两题有且只有一个表达数量关系的条件短语不同。除此处外连标点都相同。两题所有阿拉伯数字和数量词都相同且顺序一致，不能只改数字或日期。变化短语中不出现任何数字。两题分别写完整的解答和中文 audit。
【需要修订的初稿】
[{"kind":"contrast_a","question":"A tank contains 960 liters of water. The main pump removes 40 liters per day from the start until the tank is empty. An auxiliary pump removes 8 liters per day during the first 5 days only. No water enters the tank. How many days does it take to empty the tank?","answer":"The main pump runs from the start, so both pumps remove water during the first 5 days.\nTheir combined rate is 40 + 8 = 48 liters per day. They remove 48 × 5 = 240 liters in those 5 days.\nThe tank then contains 960 − 240 = 720 liters.\nThe main pump needs another 720 ÷ 40 = 18 days.\nThe total time is 5 + 18 = 23 days.\n#### 23","covers":[7304],"audit":"变化短语为“from the start until the tank is empty”。关键算式：5＋[960−(40＋8)×5]÷40＝23。验算：40×23＋8×5＝960。误用B的前5天仅辅助泵运行的操作，会得5＋(960−8×5)÷40＝28天。"},{"kind":"contrast_b","question":"A tank contains 960 liters of water. The main pump removes 40 liters per day from the end of day 5 until the tank is empty. An auxiliary pump removes 8 liters per day during the first 5 days only. No water enters the tank. How many days does it take to empty the tank?","answer":"The main pump starts at the end of day 5, so only the auxiliary pump removes water during the first 5 days.\nIt removes 8 × 5 = 40 liters, leaving 960 − 40 = 920 liters.\nThe main pump then needs 920 ÷ 40 = 23 days to remove the remaining water.\nThese 23 days come after the first 5 days, so the total time is 5 + 23 = 28 days.\n#### 28","covers":[7304],"audit":"变化短语为“from the end of day 5 until the tank is empty”，其余题干与A完全一致。关键算式：5＋(960−8×5)÷40＝28。验算：8×5＋40×(28−5)＝960。误用A的前5天两泵并行操作，会得5＋[960−(40＋8)×5]÷40＝23天。"}]
