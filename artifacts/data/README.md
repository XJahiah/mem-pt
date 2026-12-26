# 数据索引

| 路径 | 用途 |
|---|---|
| [raw](raw/) | GSM8K 原始训练集 7,473 题和测试集 1,319 题 |
| [rollouts/train](rollouts/train/) | 234 个原始分片，239,136 条回答，每题 32 条 |
| [rollouts/test](rollouts/test/) | 底座贪心生成，测试题每题一条 |
| [rollouts/train_questions.csv](rollouts/train_questions.csv) | 初始分组为 222、205、379、6,667 题，边界值归入右侧分组 |
| [cleaning](cleaning/) | 分阶段复核依据、错标与暂存记录、判分变化、原始样本和清洗输出 |
| [banks](banks/) | 训练选用的 Bank 1、2、3 分别为 76、132、270 题，题号 5521 只计一次 |
| [memories/memory.jsonl](memories/memory.jsonl) | 教师确认的 76 条 Memory，417 个题内错误模式 |
| [memories/groups.json](memories/groups.json) | 65 个教师分组 |
| [synthetic/bank1-sft.jsonl](synthetic/bank1-sft.jsonl) | 325 道已审核合成题，只含题目和参考解 |
| [sft](sft/) | 三份训练集快照，用于重建时逐字节比对 |

`bank1-full.jsonl`、`bank1-groups.jsonl`、`bank1-sft.jsonl` 是同一批合成题的不同形式，不能叠加。学生的失败回答只用于分析。Bank 4 没有做全量清洗，阶段性转入记录在 `cleaning/*/banks/bank4.jsonl` 中。

本目录用于保存可复核的快照。新生成的数据和新训练的输出分别写入独立的 `experiments/<名称>/`。
