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
{"group":{"group_id":"G404","members":[{"task_id":404,"e":2,"evidence":"全年生产应计1344×12，只有消费限定在9月至12月的122天，不能把生产也截成这4个月。"}],"rule":"生产与消费起止时间不同时，把消费开始日期误当生产边界；应分别累计流入和流出，再结算期末库存。","contrast":"只改生产开始日期：全年生产时算1344×12−27×122=12834；明确9月才开始生产时算1344×4−27×122=2082。","check":"原题消费前8个月与消费期间4个月的产出都须计入，分段库存结算应等于全年生产减实际消费。"},"sources":[{"task_id":404,"e":2,"C":{"model":"Qwen2.5-3B-Instruct","rollout_num":32,"correct_num":1,"failure_num":31,"accuracy":0.03125,"bank":1},"question":"A hay farmer harvested 560 bales of hay from 5 acres of grass per month last year. This year, he planted an additional 7 acres of grass. If the farmer also owns 9 horses and each horse consumes 3 bales of hay a day, how many bales of hay would the farmer have left by the end of December if he starts feeding them this year's hay beginning the first day of September?","reference_solution":"For every acre of grass, the farmer can harvest 560/5 = <<560/5=112>>112 bales of hay each month.\nThis year, the farmer has 7 + 5 = <<7+5=12>>12 acres of grass.\nHe can expect to harvest 12 x 112 = <<12*112=1344>>1344 bales of hay per month.\nThe total hay production this year is 1344*12 = <<1344*12=16128>>16128\nFrom September to December, the farmer would have to feed his horses for a total of 30 + 31 + 30 + 31 = <<30+31+30+31=122>>122 days\nEach day his horse eats a total of 3*9 = <<3*9=27>>27 bales of hay.\nFor the 122 days, the horses will eat a total of 27*122 = <<27*122=3294>>3294 bales.\nThe total number of bales remaining will be 16128-3294 = <<16128-3294=12834>>12834.\n#### 12834","target":{"error_type":"混淆生产累计区间与消费区间","failure_ratio":0.6129,"error_principle":"把开始消耗库存的日期错误地当作生产开始或结束的日期，只计算消费期间的产出，或只保留消费开始之前的产出，遗漏全年生产的一部分。","error_triple":["生产与消费具有不同的起止时间，要求期末剩余库存","将生产区间截断为消费期间或消费前期间","期末库存漏计其他生产时段的产出"],"missing_skill":"分别建立流入、流出时间轴并进行库存结算的能力不稳定。","correct_strategy":"分别确定生产累计区间、消费累计区间和结算时点，再使用期末库存＝期初库存＋累计生产－累计消费；消费开始不意味着生产开始或停止。","verification_rule":"将生产时间轴分为消费前和消费期间两段，检查两段产出是否均计入；分段结算结果应与完整生产区间直接结算一致。"}}]}

【本次为已生成内容的局部复核】
原来的其余题目已通过复核，请不要重复输出。仅返回 contrast_a、contrast_b，按原顺序和 JSON 字段输出。仅对这次修订放宽输出题数，其余规则保持不变。无问题时 issue 为空字符串。
两题只把月份从 January 换到 September，容易退化成换时间参数。让两题都写明完全相同的全年和发货期。只换一个条件短语，改变生产是否也受发货时段限制。保留两种全年总产量、答案及原考点。
两题有且只有一个表达数量关系的条件短语不同。除此处外连标点都相同。两题所有阿拉伯数字和数量词都相同且顺序一致，不能只改数字或日期。变化短语中不出现任何数字。两题分别写完整的解答和中文 audit。
【需要修订的初稿】
[{"kind":"contrast_a","question":"A factory starts the year with no cartons in storage. It produces 80 cartons per month from January through December. It ships 30 cartons per month from September through December. No other cartons enter or leave storage. How many cartons are in storage at the end of December?","answer":"Production runs from January through December, which is 12 months. The factory produces 80 × 12 = 960 cartons.\nShipping runs from September through December, which is 4 months. The factory ships 30 × 4 = 120 cartons.\nThe year-end inventory is 960 − 120 = 840 cartons.\n#### 840","covers":[404],"audit":"变化短语为“from January through December”，对应全年生产。关键算式：80×12－30×4＝840。分段验算：80×8＋(80－30)×4＝840。独立复算：960－120＝840。误用B的四个月生产操作：80×4－30×4＝200，不等于840。"},{"kind":"contrast_b","question":"A factory starts the year with no cartons in storage. It produces 80 cartons per month from September through December. It ships 30 cartons per month from September through December. No other cartons enter or leave storage. How many cartons are in storage at the end of December?","answer":"Production runs from September through December, which is 4 months. The factory produces 80 × 4 = 320 cartons.\nShipping also runs for those 4 months. The factory ships 30 × 4 = 120 cartons.\nThe year-end inventory is 320 − 120 = 200 cartons.\n#### 200","covers":[404],"audit":"变化短语为“from September through December”，对应仅四个月生产；其余题干与A完全相同。关键算式：80×4－30×4＝200。分段验算：0＋(80－30)×4＝200。独立复算：320－120＝200。误用A的全年生产操作：80×12－30×4＝840，不等于200。"}]
