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
{"group":{"group_id":"G6714","members":[{"task_id":6714,"e":1,"evidence":"两项A+触发后B+为10美元、A为20美元，但A+仍固定15美元，不能把触发类别也翻倍。"}],"rule":"条件倍率有受益类别及固定例外时，把触发项误当必然享受倍率；应分别列触发前后各类别单价，只对合资格项目加成。","contrast":"只改A+是否属于翻倍范围：固定15美元时最优为2个A+加8个A，共190；若A+基础15也翻倍，则10个A+可得300。","check":"触发后单价须逐类核验为B+10、A20、A+15；原题再比较边际收益，2×15+8×20=190。"},"sources":[{"task_id":6714,"e":1,"C":{"model":"Qwen2.5-3B-Instruct","rollout_num":32,"correct_num":1,"failure_num":31,"accuracy":0.03125,"bank":1},"question":"Paul's grades last semester were very bad. To encourage him, Paul's dad promised him $5 for every B+ he gets in his next scorecard and twice that amount for every A. If Paul obtains at least two A+ he'll double the previous rewards and would receive a flat $15 for every A+ obtained (with no extra bonus). If there are 10 courses with grades in Paul's scorecard, what's the maximum amount he could receive from his dad?","reference_solution":"We know Paul would get $5 for a B+. However, we know this could be (2x) doubled if he obtains at least two A+. This means 2*$5 = $<<2*5=10>>10 for a B+ if Paul gets at least two A+\nWe know Paul would get twice the reward of a B+ if he gets an A. This means 2*$5 = $<<5*2=10>>10 for every A\nHowever, we know his reward for every A could be (2x) doubled if he obtains at least two A+. This means 2*$10 = $<<2*10=20>>20 for every A if Paul gets at least two A+\nWe learn here then that Paul will get a higher reward for obtaining A grades ($20) than getting A+ grades ($15) as long as he's able to score at least two A+.\nTo maximize his payout, Paul will need to get only (2) two A+ from his 10 courses. Therefore he should aim to get an A in the remaining 10-2 = <<10-2=8>>8 courses\nAssuming Paul can get two A+ and eight A in his next scorecard his total payout would be 2*$15 + 8*$20\nThis translates into $30 + $160 or $<<30+160=190>>190\n#### 190","target":{"error_type":"条件奖励的作用范围与例外处理错误","failure_ratio":0.9355,"error_principle":"未稳定区分触发奖励的类别、实际享受倍率的类别和明确排除加成的固定奖励，因而把倍率施加给固定奖励、重复叠加奖金，或漏掉应获得倍率的普通奖励。触发某项优惠不等于触发项本身也享受该优惠。","error_triple":["奖励规则同时包含触发条件、受益类别和固定金额例外","扩大、缩小或忽略倍率的适用范围","建立错误的条件单价表，导致后续收益计算失真"],"missing_skill":"条件修饰范围、例外条款和多级倍率的联合建模能力不稳定。","correct_strategy":"先分别记录每个类别的基础单价、加成资格和固定金额限制，再建立条件未满足与已满足时的单价表。仅对明确符合资格的基础奖励施加倍率，固定奖励不额外翻倍或累加。","verification_rule":"逐类别核对触发前后的单价：符合加成资格的类别必须按规定变化，固定金额类别必须保持不变；同时存在基础倍率和条件倍率时，两者不能漏乘。最终数值相同也不能替代对单价表的核验。"}}]}

【本次为已生成内容的局部复核】
原来的其余题目已通过复核，请不要重复输出。仅返回 contrast_a、contrast_b，按原顺序和 JSON 字段输出。仅对这次修订放宽输出题数，其余规则保持不变。无问题时 issue 为空字符串。
After at least two fragile deliveries 可能理解为只影响达标后完成的单，订单先后未知。明确结算在全天结束时进行，按全天总数判断是否达标，并追溯适用于当天所有符合条件的订单。只改变易碎件是否也翻倍。保留原答案。
两题有且只有一个表达数量关系的条件短语不同。除此处外连标点都相同。两题所有阿拉伯数字和数量词都相同且顺序一致，不能只改数字或日期。变化短语中不出现任何数字。两题分别写完整的解答和中文 audit。
【需要修订的初稿】
[{"kind":"contrast_a","question":"A courier earns a base payment of $4 per standard delivery, twice that amount per priority delivery, and $11 per fragile delivery. After at least two fragile deliveries, only the standard and priority rates are doubled, while the fragile rate stays fixed. Mira completes three standard deliveries, two priority deliveries, and two fragile deliveries. How much does she earn?","answer":"The base priority rate is 2 × $4 = $8.\nMira completes two fragile deliveries, so the bonus applies. The standard rate becomes 2 × $4 = $8, and the priority rate becomes 2 × $8 = $16. The fragile rate stays fixed at $11 because it is excluded from doubling.\nShe earns 3 × $8 + 2 × $16 + 2 × $11 = $24 + $32 + $22 = $78.\n#### 78","covers":[6714],"audit":"变化短语为“only the standard and priority rates are doubled, while the fragile rate stays fixed”。关键算式：优先基础价2×4=8；总额3×8+2×16+2×11=78。误用B的全类别翻倍操作，得3×8+2×16+2×22=100，不等于78。反算78−24−32=22=2×11。"},{"kind":"contrast_b","question":"A courier earns a base payment of $4 per standard delivery, twice that amount per priority delivery, and $11 per fragile delivery. After at least two fragile deliveries, all three rates are doubled, including the fragile rate. Mira completes three standard deliveries, two priority deliveries, and two fragile deliveries. How much does she earn?","answer":"The base priority rate is 2 × $4 = $8.\nMira completes two fragile deliveries, so all three rates are doubled. The standard rate becomes 2 × $4 = $8, the priority rate becomes 2 × $8 = $16, and the fragile rate becomes 2 × $11 = $22.\nShe earns 3 × $8 + 2 × $16 + 2 × $22 = $24 + $32 + $44 = $100.\n#### 100","covers":[6714],"audit":"变化短语为“all three rates are doubled, including the fragile rate”。除该条件分句外与A完全相同。关键算式：优先基础价2×4=8；总额3×8+2×16+2×22=100。误用A的固定易碎件单价操作，得3×8+2×16+2×11=78，不等于100。反算100−24−32=44=2×22。"}]
