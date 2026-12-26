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
{"group":{"group_id":"G6427","members":[{"task_id":6427,"e":1,"evidence":"6个完整日是固定144小时，再按每天16小时安排需9天，不能先算6×16而把完整日改成工作日。"}],"rule":"累计工作量以完整日等效时长给出时，把24小时单位误当每日排班时长；应先固定总小时数，再除每天工作小时数。","contrast":"只改6日的含义：6个完整日等效工作量需6×24÷16=9个工作日，总计19天；明确6个16小时工作日则审议6天，总计16天。","check":"累计审议小时数必须为6×24=144，排班变化不应改变该工作量；总天数为2+8+144/16。"},"sources":[{"task_id":6427,"e":1,"C":{"model":"Qwen2.5-3B-Instruct","rollout_num":32,"correct_num":4,"failure_num":28,"accuracy":0.125,"bank":1},"question":"John ends up serving on jury duty.  Jury selection takes 2 days.  The trial itself lasts 4 times as long as jury selection  It is a complicated trial.  The number of hours spent in jury deliberation was the equivalent of 6 full days.  They spend 16 hours a day in deliberation.  How many days does John spend on jury duty?","reference_solution":"Deliberation ended up taking 6 * 24 = <<6*24=144>>144 hours\nThat means they spent 144 / 16 = <<144/16=9>>9 days in deliberation\nThe trial lasted 2 * 4 = <<2*4=8>>8 days\nSo he spent 2 + 8 + 9 = <<2+8+9=19>>19 days on jury duty\n#### 19","target":{"error_type":"混淆完整日与每日工作时长","failure_ratio":1,"error_principle":"将表示累计时长的“若干完整日”误解为按每日工作时长安排的若干工作日，使用每日工作小时数而非完整日的24小时换算总小时数。这改变了题目给定的总工作量；随后再除以同一工作时长也不能纠正这一语义错误。","error_triple":["累计工作时长以完整日的等效时长给出，同时另给每日工作小时数","用等效完整日数乘以每日工作小时数来计算总小时数","错误地让给定总工作量依赖每日安排，导致总小时数计算错误"],"missing_skill":"区分时长计量单位与每日工作安排的能力不稳定。","correct_strategy":"先识别各数量的语义角色：完整日是24小时的时长单位，每日工作小时数是安排速率。先用完整日数乘24得到固定总小时数，再用总小时数除以每日工作小时数求实际工作天数。","verification_rule":"核对总小时数是否等于等效完整日数乘24；在累计工作量不变时，改变每日工作小时数不应改变总小时数。不能仅凭单位能够约分就认定换算正确。"}}]}

【本次为已生成内容的局部复核】
原来的其余题目已通过复核，请不要重复输出。仅返回 contrast_a、contrast_b，按原顺序和 JSON 字段输出。仅对这次修订放宽输出题数，其余规则保持不变。无问题时 issue 为空字符串。
原来把 24-hour 直接换为 12-hour。共同题干同时给出两种时间单位的明确定义，变化短语中只改变工作量按哪种时间单位记录。数字序列保持完全一致，保留原答案。
两题有且只有一个表达数量关系的条件短语不同。除此处外连标点都相同。两题所有阿拉伯数字和数量词都相同且顺序一致，不能只改数字或日期。变化短语中不出现任何数字。两题分别写完整的解答和中文 audit。
【需要修订的初稿】
[{"kind":"contrast_a","question":"A testing team spends 2 days setting up equipment. Its total testing time is the equivalent of 4 full 24-hour days. The team tests for 12 hours per day and then spends 3 days writing its report. These stages take place one after another without any days off. How many days does the team spend on the entire project?","answer":"The testing time is measured in full 24-hour days, so the total testing time is 4 × 24 = 96 hours.\nAt 12 testing hours per day, testing takes 96 ÷ 12 = 8 days.\nThe entire project takes 2 + 8 + 3 = 13 days.\n#### 13","covers":[6427],"audit":"变化短语：“the equivalent of 4 full 24-hour days”。关键算式：4×24÷12=8天；总计2+8+3=13天。验算：8×12=96=4×24小时。若套用B的操作，以4×12计总工时，则得2+(4×12÷12)+3=9天，不等于13天。"},{"kind":"contrast_b","question":"A testing team spends 2 days setting up equipment. Its total testing time is the equivalent of 4 scheduled 12-hour workdays. The team tests for 12 hours per day and then spends 3 days writing its report. These stages take place one after another without any days off. How many days does the team spend on the entire project?","answer":"The testing time is measured in scheduled 12-hour workdays, so the total testing time is 4 × 12 = 48 hours.\nAt 12 testing hours per day, testing takes 48 ÷ 12 = 4 days.\nThe entire project takes 2 + 4 + 3 = 9 days.\n#### 9","covers":[6427],"audit":"变化短语：“the equivalent of 4 scheduled 12-hour workdays”。关键算式：4×12÷12=4天；总计2+4+3=9天。验算：4×12=48小时。若套用A的操作，以4×24计总工时，则得2+(4×24÷12)+3=13天，不等于9天。两题除该短语外完全相同。"}]
