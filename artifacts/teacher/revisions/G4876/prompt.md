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
{"group":{"group_id":"G4876","members":[{"task_id":4876,"e":1,"evidence":"年度日收入应乘365、月支出应乘12，不能用30天每月推成360天或把月支出错误折成日支出。"}],"rule":"日收入与月支出换算成年量时，把每月30天近似当精确关系；应直接按目标年度分别乘年天数与12个月。","contrast":"只改年度约定：普通365天年罚款为(800万×365−3000万×12)×1%=2560万；明确360天计费年时为2520万。","check":"全年收入除以日收入须为365，全年支出除以月支出须为12；两个时间口径不能被30天近似破坏。"},"sources":[{"task_id":4876,"e":1,"C":{"model":"Qwen2.5-3B-Instruct","rollout_num":32,"correct_num":2,"failure_num":30,"accuracy":0.0625,"bank":1},"question":"MegaCorp got caught leaking carcinogens into the water supply and is being fined 1% of its annual profits. Every day MegaCorp earns $3,000,000 from mining and $5,000,000 from oil refining. Its monthly expenses are $30,000,000. How much is MegaCorp's fine in dollars?","reference_solution":"First find MegaCorp's total daily profits: $3,000,000 + $5,000,000 = $<<3000000+5000000=8000000>>8,000,000\nThen multiply that number by the number of days in a year to find their annual profits: 365 days/year * $8,000,000 = $<<365*8000000=2920000000>>2,920,000,000\nThen multiply their monthly expenses by the number of months in a year to find their annual expenses: $30,000,000/month * 12 months = $<<30000000*12=360000000>>360,000,000\nThen subtract their annual expenses from their annual earnings to find their annual profit: $2920000000 - $360,000,000 = $2,560,000,000\nThen multiply the annual profits by the percentage paid for the fine to find the value of the fine in dollars: $2,560,000,000 * 1% = $<<2560000000*1*.01=25600000>>25,600,000\n#### 25600000","target":{"error_type":"将每月30天的近似当作精确年度换算","failure_ratio":0.9333,"error_principle":"在没有授权使用近似值的情况下，将每月固定为30天。多数轨迹据此把全年收入按360天计算；另有轨迹先将月支出除以30，再乘365，使全年支出相当于超过12个月的支出。两种路径都改变了原有时间口径，后续算术即使正确也无法得到准确结果。","error_triple":["收入按天给出、支出按月给出，目标为年度净收益","用每月30天进行精确换算，并将其与12个月或365天的年度口径组合","全年收入少计，或全年支出多计，导致年度净收益及其百分比金额偏低"],"missing_skill":"日、月、年混合时间单位下的精确换算与近似误差控制能力不稳定。","correct_strategy":"直接将各项流量转换到目标年度：日收入乘全年天数，月支出乘12，再相减。未给定特殊约定时，按题目采用的普通年365天计算，避免绕经固定30天的月份。","verification_rule":"分别检查全年收入除以日收入是否等于365、全年支出除以月支出是否等于12。若使用月均天数，必须满足12倍月均天数等于全年天数，不能同时把30天/月和365天/年当作精确关系。"}}]}

【本次为已生成内容的局部复核】
原来的其余题目已通过复核，请不要重复输出。仅返回 contrast_a、contrast_b，按原顺序和 JSON 字段输出。仅对这次修订放宽输出题数，其余规则保持不变。无问题时 issue 为空字符串。
B 单方面增加 30。A 和 B 共同题干须同时定义自然日计费和标准月计费的规则与数值。只改变实际采用哪种合同条款，明确全年均出租且成本按月，保留两种原答案。
两题有且只有一个表达数量关系的条件短语不同。除此处外连标点都相同。两题所有阿拉伯数字和数量词都相同且顺序一致，不能只改数字或日期。变化短语中不出现任何数字。两题分别写完整的解答和中文 audit。
【需要修订的初稿】
[{"kind":"contrast_a","question":"A storage company has a contract with a daily rental rate of $80. It pays $600 in operating costs each month. The year has 365 calendar days and 12 months. Under the contract, rental income is calculated using actual calendar days. How many dollars of profit does the company make for the year?","answer":"The contract uses actual calendar days, so rental income covers 365 days: 80 × 365 = $29,200.\nOperating costs are monthly, so annual costs are 600 × 12 = $7,200.\nAnnual profit is 29,200 − 7,200 = $22,000.\n#### 22000","covers":[4876],"audit":"变化短语：\"rental income is calculated using actual calendar days\"。关键式：80×365−600×12=22000。验算：29200÷80=365，7200÷600=12；22000+7200=29200。误套B的合同计费操作：80×(30×12)−600×12=21600，异于正解。两题除该条件分句外完全相同。"},{"kind":"contrast_b","question":"A storage company has a contract with a daily rental rate of $80. It pays $600 in operating costs each month. The year has 365 calendar days and 12 months. Under the contract, rental income is calculated using exactly 30 billable days for each month. How many dollars of profit does the company make for the year?","answer":"The contract credits exactly 30 billable days per month, so the year has 30 × 12 = 360 billable days for rental income.\nAnnual rental income is 80 × 360 = $28,800.\nOperating costs are monthly, so annual costs are 600 × 12 = $7,200.\nAnnual profit is 28,800 − 7,200 = $21,600.\n#### 21600","covers":[4876],"audit":"变化短语：\"rental income is calculated using exactly 30 billable days for each month\"。关键式：80×(30×12)−600×12=21600。此处360天由合同明确授权，并非擅自近似自然年。验算：28800÷80=360=30×12，7200÷600=12；21600+7200=28800。误套A的自然日操作：80×365−600×12=22000，异于正解。"}]
