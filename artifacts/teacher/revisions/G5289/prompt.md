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
{"group":{"group_id":"G5289","members":[{"task_id":5289,"e":2,"evidence":"每周纸重1000磅只是一周小计，须乘10周得10000磅，再换为5吨计价。"}],"rule":"任务跨多个重复周期时，把单周期总量误当全时段累计量；应显式乘周期数后再换算和计价。","contrast":"只把持续10周改为1周：原条件1000×10÷2000×20=100美元，改变后为10美元。","check":"最终金额必须实际依赖周数；其他条件不变，周期数翻倍时总重量与金额都应翻倍。"},"sources":[{"task_id":5289,"e":2,"C":{"model":"Qwen2.5-3B-Instruct","rollout_num":32,"correct_num":4,"failure_num":28,"accuracy":0.125,"bank":1},"question":"John decides to stop delivering the newspapers he is supposed to deliver and instead steals them to recycle them for cash.  The Monday-Saturday papers weigh 8 ounces each.  The Sunday paper weighs twice as much.  He is supposed to deliver 250 papers a day.  He doesn't deliver them for 10 weeks.  If one ton of paper recycles for $20, how much did he make?","reference_solution":"We know that 7-1=6 days the paper weighs 8 ounces\nSo those contribute 6*8=<<6*8=48>>48 ounces per week\nSo in total a weekly delivery of papers weighs 48+16=<<48+16=64>>64 ounces\nThat means it weighs 64/16=<<64/16=4>>4 pounds\nSo each week he delivers 4*250=<<4*250=1000>>1000 pounds of paper\nSo in 10 weeks, he delivers 10*1000=<<10*1000=10000>>10000 pounds of paper\nThat weighs 10000/2000=<<10000/2000=5>>5 tons of paper\nSo he makes 5*20=$<<5*20=100>>100 from recycling the paper\n#### 100","target":{"error_type":"遗漏完整时段的周期倍数","failure_ratio":0.3214,"error_principle":"只求出一个周期或近似一个周期内的重量，就将其当作整个持续时段的重量。题目中的持续周期数虽可能在文字中出现，却没有进入最终有效计算。","error_triple":["任务要求累计多个重复周期的总量","计算单周期总量后直接换算单位并计价","最终结果只覆盖局部时段"],"missing_skill":"将持续时间条件完整纳入最终计算链的能力不稳定。","correct_strategy":"明确标记单周期总量，随后单独执行“单周期总量×周期数”，完成时间累计后再进行单位换算和计价。","verification_rule":"从最终金额逆向追踪计算依赖，确认持续周期数实际参与运算；其他条件不变时，周期数增加一倍，最终金额也应增加一倍。"}}]}

【本次为已生成内容的局部复核】
原来的其余题目已通过复核，请不要重复输出。仅返回 contrast_a、contrast_b，按原顺序和 JSON 字段输出。仅对这次修订放宽输出题数，其余规则保持不变。无问题时 issue 为空字符串。
A 与 B 分别多写了 one 和 8。保持两个题干给的所有数词逐一相同，只改变报表指标的含义是周均重量还是项目总重量。保留原考点与数值答案。
两题有且只有一个表达数量关系的条件短语不同。除此处外连标点都相同。两题所有阿拉伯数字和数量词都相同且顺序一致，不能只改数字或日期。变化短语中不出现任何数字。两题分别写完整的解答和中文 audit。
【需要修订的初稿】
[{"kind":"contrast_a","question":"A recycling center runs a metal collection project for 8 weeks. Its report lists a weight of 600 pounds. This weight covers one week of the project. The collection amount is the same each week. The center sells all the metal collected during the project for $40 per ton, and one ton equals 2,000 pounds. How much money does the center receive?","answer":"The report's 600 pounds covers one week, so the weight for all 8 weeks is 600 × 8 = 4,800 pounds.\nThis equals 4,800 ÷ 2,000 = 2.4 tons.\nThe center receives 2.4 × 40 = $96.\n#### 96","covers":[5289],"audit":"变化短语：\"one week of the project\"。关键算式：600×8÷2000×40=96。独立复算：每周600÷2000×40=12美元，8周为12×8=96美元。误用B的处理，不再乘8，则600÷2000×40=12美元，与96不同。"},{"kind":"contrast_b","question":"A recycling center runs a metal collection project for 8 weeks. Its report lists a weight of 600 pounds. This weight covers all 8 weeks of the project. The collection amount is the same each week. The center sells all the metal collected during the project for $40 per ton, and one ton equals 2,000 pounds. How much money does the center receive?","answer":"The report's 600 pounds already covers all 8 weeks, so it is the project's total weight and does not need another factor of 8.\nThis equals 600 ÷ 2,000 = 0.3 tons.\nThe center receives 0.3 × 40 = $12.\n#### 12","covers":[5289],"audit":"变化短语：\"all 8 weeks of the project\"。关键算式：600÷2000×40=12。独立复算：每周600÷8=75磅，每周收入75÷2000×40=1.5美元，8周为12美元。误用A的处理，把已累计重量再乘8，则600×8÷2000×40=96美元，与12不同。两题仅替换所摘录短语。"}]
