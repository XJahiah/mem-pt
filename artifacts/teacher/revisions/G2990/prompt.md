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
{"group":{"group_id":"G2990","members":[{"task_id":2990,"e":9,"evidence":"新增冠珠应为2×3=6、原有应为18；最高频错误是在错误关系反复产生矛盾后仍重复求解而不修订关系。"}],"rule":"同一模型反复产生不可能库存时，把重复代数运算误当纠错；应确认代数后停止复算，检查新增、归还、原有及比例主语，并实质修订错误关系。","contrast":"只改三分之一的主语：仅新增6颗是原有的三分之一时，原有18、最终24；若归还加新增的9颗是原有的三分之一，则原有27、最终33。","check":"原题应同时满足新增6、6=原有÷3、最终=原有−3+3+6；重试若未改变错误定义或约束，不算完成模型纠正。"},"sources":[{"task_id":2990,"e":9,"C":{"model":"Qwen2.5-3B-Instruct","rollout_num":32,"correct_num":3,"failure_num":29,"accuracy":0.09375,"bank":1},"question":"A dragon hoards jewels and gold in its cave. A jealous king snuck in and stole three prize jewels. The dragon burned him to a crisp and stole back its jewels, along with twice as many of the king’s crown jewels from his crown that melted in the dragon’s fire. The new jewels were a third of the number of jewels the dragon had owned before. How many jewels did the dragon own in the end?","reference_solution":"The dragon stole 2 * 3 = <<2*3=6>>6 of the king’s crown jewels.\nThe dragon owned 6 * 3 = <<6*3=18>>18 jewels before the theft.\nThus, the dragon owned 18 + 6 = <<18+6=24>>24 jewels in the end.\n#### 24","target":{"error_type":"矛盾后重复求解而不修正模型","failure_ratio":0.7241,"error_principle":"21条失败轨迹多次声称重新理解或纠正，却继续求解相同的错误关系。重复计算不会改变方程的语义，部分轨迹因此循环直至输出截断。","error_triple":["同一方程反复产生负数、零库存或不可能关系","保留原有定义和关系，只重复代数步骤","矛盾持续存在并消耗推理预算"],"missing_skill":"基于矛盾定位模型层错误并实施实质性修订的能力不稳定。","correct_strategy":"首次确认代数无误后停止重复运算，转而检查变量含义、事件时点、倍数基准和比例主语，并明确指出修改了哪项关系。","verification_rule":"每次重试必须包含可识别的定义或约束修订；若方程没有变化，不能将其视为新的纠错尝试。"}}]}

【本次为已生成内容的局部复核】
原来的其余题目已通过复核，请不要重复输出。仅返回 contrast_a、contrast_b，按原顺序和 JSON 字段输出。仅对这次修订放宽输出题数，其余规则保持不变。无问题时 issue 为空字符串。
A 重复出现 10，B 改成了 15。只用定语区分比例主语是捐赠书还是交付的所有书，把主语中多写的数词去掉，由学生自行汇总。保留原先的其他条件及答案。
两题有且只有一个表达数量关系的条件短语不同。除此处外连标点都相同。两题所有阿拉伯数字和数量词都相同且顺序一致，不能只改数字或日期。变化短语中不出现任何数字。两题分别写完整的解答和中文 audit。
【需要修订的初稿】
[{"kind":"contrast_a","question":"A reading room lends out 5 books. A delivery later brings back all 5 borrowed books together with 10 donated books. The 10 donated books equal one-third of the number of books the reading room owned before the loan. There are no other changes to its stock. How many books does the reading room have after the delivery?","answer":"The 10 donated books equal one-third of the original stock.\nOriginal stock = 10 × 3 = 30 books.\nThe 5 returned books restore books already owned, while the 10 donated books increase the stock.\nFinal stock = 30 - 5 + 5 + 10 = 40 books.\nCheck: 30 ÷ 3 = 10, and 40 - 10 = 30.\n#### 40","covers":[2990],"audit":"变化短语为“The 10 donated books”。本题关键式：原有=10×3=30，最终=30−5+5+10=40。验算：30÷3=10。若误用B的处理，把整批15本作为三分之一，则得15×3+10=55，不等于40。"},{"kind":"contrast_b","question":"A reading room lends out 5 books. A delivery later brings back all 5 borrowed books together with 10 donated books. All 15 delivered books equal one-third of the number of books the reading room owned before the loan. There are no other changes to its stock. How many books does the reading room have after the delivery?","answer":"All 15 delivered books, including the 5 returns and 10 donations, equal one-third of the original stock.\nOriginal stock = 15 × 3 = 45 books.\nOnly the 10 donated books increase the stock beyond its original amount.\nFinal stock = 45 - 5 + 5 + 10 = 55 books.\nCheck: 45 ÷ 3 = 15, and 55 - 10 = 45.\n#### 55","covers":[2990],"audit":"变化短语为“All 15 delivered books”；除此处外题干与A完全相同。本题关键式：原有=(5+10)×3=45，最终=45−5+5+10=55。验算：45÷3=15。若误用A的处理，只把新增10本作为三分之一，则得10×3+10=40，不等于55。"}]
