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
{"group":{"group_id":"G3615","members":[{"task_id":3615,"e":6,"evidence":"延续历史平均只适用于其余10人，他们历史共50次、每人每场1次，无需指定最佳球员未来贡献。"}],"rule":"预测条件只覆盖指定子群体时，擅自扩展到全体或补定范围外成员表现；应仅延续明确受约束群体的速率。","contrast":"只改延续条件的覆盖人数：其余10人都延续时，可算每人未来6场共6次；若只保证其中9人延续，则原先10人的未来人均量无法唯一确定。","check":"按参考目标只统计其余10人，计算为(15×5−25)÷10÷5×6=6；改变最佳球员未来表现不应影响该结果。"},"sources":[{"task_id":3615,"e":6,"C":{"model":"Qwen2.5-3B-Instruct","rollout_num":32,"correct_num":4,"failure_num":28,"accuracy":0.125,"bank":1},"question":"A baseball team has averaged 15 hits per game over their first 5 games. There are 11 players on the team. Their best player has 25 total hits. If the other players continue their average over the next 6 games, how many hits will each player average across the 6 games in total?","reference_solution":"The best player averages 5 hits a game because 25 / 5 = <<25/5=5>>5\nThe rest of the team averages 10 hits a game because 15 - 5 = <<15-5=10>>10\nThe rest of the players average 1 hit a game because 10 / 10 = <<10/10=1>>1\nThey will average 6 hits per player over the next 6 games because 6 x 1 = <<6*1=6>>6\n#### 6","target":{"error_type":"无依据扩展预测条件或指定额外贡献","failure_ratio":0.5,"error_principle":"将仅适用于指定子群体的平均水平延续条件扩展为全体条件，或擅自把目标外成员的历史累计量、其他成员的平均量或零值当成其未来贡献。历史累计量本身并不能确定未来累计量。","error_triple":["已知指定子群体延续历史平均水平，而目标外成员的未来表现未给定","擅自延续全体平均，或给目标外成员指定未经推导的未来贡献","引入不受题设支持的预测量，并可能污染目标统计量"],"missing_skill":"限制条件适用范围、区分已知与假设，以及排除无关预测变量的能力不稳定。","correct_strategy":"只对题目明确指定的群体延续相应速率；若目标是该子群体的人均量，无需预测被排除成员的未来表现，也不应将其贡献重新加入。","verification_rule":"每个未来贡献都应有明确的适用条件和速率推导；更改目标外成员的未来表现不应改变仅针对目标子群体的答案。"}}]}

【本次为已生成内容的局部复核】
原来的其余题目已通过复核，请不要重复输出。仅返回 transfer，按原顺序和 JSON 字段输出。仅对这次修订放宽输出题数，其余规则保持不变。无问题时 issue 为空字符串。
原迁移题中实验泵与普通泵的平均值完全相同，误用全组均值也能答对。保留原情境和考点，选取使误用六台泵均值必定出错的数据。解答按指定子群体的历史均值计算，audit 里核对两种结果。只返回 transfer。
【需要修订的初稿】
[{"kind":"transfer","question":"A greenhouse recorded water use for six irrigation pumps over a 5-day period. Its log shows:\nAll six pumps combined: 3,600 liters\nExperimental pump: 600 liters\nThe five regular pumps will maintain their combined average daily water use for the next 3 days. What will be the average total water use, in liters, per regular pump over those next 3 days?","answer":"The five regular pumps used 3,600 − 600 = 3,000 liters during the recorded 5 days.\nTheir combined daily average was 3,000 ÷ 5 = 600 liters.\nThe continuing-average condition applies only to these five pumps, so their total use over the next 3 days will be 600 × 3 = 1,800 liters.\nThe average total per regular pump will be 1,800 ÷ 5 = 360 liters. No prediction for the experimental pump is needed.\n#### 360","covers":[3615],"audit":"迁移到设备用水并以记录条目呈现历史累计量。验算：(3600−600)÷5×3÷5=360；360×5÷3=600升/天。改变实验泵未来用水量不影响五台常规泵的答案。"}]
