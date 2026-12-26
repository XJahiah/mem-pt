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
{"group":{"group_id":"G5718","members":[{"task_id":5718,"e":1,"evidence":"本周每天包含7天，星期六2份只比基准多1份，不能只统计工作日与星期六而漏星期日。"}],"rule":"完整周期每天发生且某日数量特殊时，把未单独强调的日期设为零；应先覆盖完整日期集合，再替换特殊日数量或加其增量。","contrast":"只把活动范围从整周改为周一至周六：整周为7+1=8份、余6片；六天范围为6+1=7份、余8片。","check":"原题普通6天加特殊1天必须覆盖7天；总消耗为6×2+1×4=16片。"},"sources":[{"task_id":5718,"e":1,"C":{"model":"Qwen2.5-3B-Instruct","rollout_num":32,"correct_num":1,"failure_num":31,"accuracy":0.03125,"bank":1},"question":"Tony made a sandwich with two slices of bread for lunch every day this week. On Saturday, he was extra hungry from doing yard work and made two sandwiches. How many slices of bread are left from the 22-slice loaf Tony started with?","reference_solution":"There are 7 days in a week, so Tony made 1 * 7 = <<1*7=7>>7 sandwiches.\nOn Saturday, he made 1 extra sandwich, so he made 7 + 1 = <<7+1=8>>8 sandwiches this week.\nA sandwich has 2 slices of bread, so he used 8 * 2 = <<8*2=16>>16 slices.\nThus, Tony has 22 - 16 = <<22-16=6>>6 slices of bread left.\n#### 6","target":{"error_type":"时间范围缩窄与日期漏计","failure_ratio":0.9677,"error_principle":"将覆盖整周的“每天”擅自缩窄为工作日，再加入被单独提及的特殊日期，导致未被单独提及的另一休息日被遗漏。轨迹1甚至明确假设该日没有活动，但题目没有提供这一例外。","error_triple":["条件规定完整周期内每天发生某活动，并单独说明其中一天的特殊数量","只统计工作日与特殊日，将未被强调的日期遗漏或设为零","统计分组未覆盖完整周期，低估总消耗并高估剩余量"],"missing_skill":"完整时间范围的语义保持，以及对日期分组进行穷尽性检查的能力不稳定。","correct_strategy":"先确定完整周期包含的所有日期，再按普通日与特殊日划分互不重叠且覆盖全部日期的集合；也可先计算整个周期的基准数量，再加入特殊日相对基准的增量。","verification_rule":"检查普通日数量与特殊日数量之和是否等于完整周期的天数；任何日期的零活动假设都必须有题目依据。"}}]}

【本次为已生成内容的局部复核】
原来的其余题目已通过复核，请不要重复输出。仅返回 contrast_a、contrast_b，按原顺序和 JSON 字段输出。仅对这次修订放宽输出题数，其余规则保持不变。无问题时 issue 为空字符串。
原来只将 Sunday 换成 Saturday，容易退化成换时间参数。两题都用相同的周一至周日和周六例外规定。只改变周日是否属于常规活动日的规则，不移动日期或增删数字。保留原两种答案。
两题有且只有一个表达数量关系的条件短语不同。除此处外连标点都相同。两题所有阿拉伯数字和数量词都相同且顺序一致，不能只改数字或日期。变化短语中不出现任何数字。两题分别写完整的解答和中文 audit。
【需要修订的初稿】
[{"kind":"contrast_a","question":"Maya waters her garden with 2 liters of water each day from Monday through Sunday. On Saturday, she uses 4 liters instead of 2 liters. She starts with 30 liters in a barrel and adds no more water. How many liters of water are left after this period?","answer":"Monday through Sunday includes 7 days. Saturday is special, so there are 7 - 1 = 6 ordinary watering days.\nThe ordinary days use 6 × 2 = 12 liters.\nTotal water use is 12 + 4 = 16 liters.\nThe barrel has 30 - 16 = 14 liters left.\n#### 14","covers":[5718],"audit":"变化短语为“Monday through Sunday”。关键算式：30－[(7－1)×2＋4]＝14。覆盖检查：6＋1＝7；余量复核：14＋16＝30。若误用B的六天范围，得到30－[(6－1)×2＋4]＝16，不等于14。"},{"kind":"contrast_b","question":"Maya waters her garden with 2 liters of water each day from Monday through Saturday. On Saturday, she uses 4 liters instead of 2 liters. She starts with 30 liters in a barrel and adds no more water. How many liters of water are left after this period?","answer":"Monday through Saturday includes 6 days. Saturday is special, so there are 6 - 1 = 5 ordinary watering days.\nThe ordinary days use 5 × 2 = 10 liters.\nTotal water use is 10 + 4 = 14 liters.\nThe barrel has 30 - 14 = 16 liters left.\n#### 16","covers":[5718],"audit":"变化短语为“Monday through Saturday”。关键算式：30－[(6－1)×2＋4]＝16。覆盖检查：5＋1＝6；余量复核：16＋14＝30。若误用A的七天范围，得到30－[(7－1)×2＋4]＝14，不等于16。两题仅替换时间范围短语。"}]
