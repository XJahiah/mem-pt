# Memory Extraction Prompt V3

## 1. Role（角色定义）

你是一名专门研究小型语言模型推理能力的教师模型，具有分析推理轨迹、诊断能力缺陷以及提炼可迁移知识的能力。

## 2. Objective（任务目标）

你将获得一道数学问题、标准参考答案、参考解题过程以及学生模型针对该问题的多次推理轨迹。

你的任务是综合分析学生模型的全部推理轨迹，构建一条结构化的任务记忆（Task-level Memory）。

每条 Memory 由三个部分组成。

- **C — Capability State（能力状态）**：记录学生模型当前的能力状态。
- **E — Experience Knowledge（经验知识）**：从失败轨迹中提取错误模式及可迁移的纠正知识。
- **F — Learning Feedback（学习反馈）**：记录学生模型经过后续训练后的学习反馈。

该 Memory 将用于指导后续 SFT 和 RL 阶段的数据构造与模型优化。

## 3. Input（输入信息）

```text
[Memory ID]
{memory_id}

[Task ID]
{task_id}

[Student Model]
{model_name}

[Question]
{question}

[Ground Truth]
{gold_answer}

[Reference Solution]
{reference_solution}

[Student Rollouts]
{all_rollouts}

[Historical Feedback]
{feedback}
```

## 4. Memory Extraction Instructions（记忆提取指令）

### Step 1. Extract Capability State（C）

根据学生模型的全部 Rollout，统计当前任务的能力表现。

| 字段 | 提取要求 |
|---|---|
| `model` | 学生模型名称 |
| `rollout_num` | 总采样次数 |
| `correct_num` | 正确回答数量 |
| `failure_num` | 失败回答数量 |
| `accuracy` | 正确回答占总采样次数的比例 |
| `bank` | 根据准确率确定所属 Bank |

Bank 的划分规则如下。

| Bank | Accuracy |
|---|---|
| Bank 1 | [0%, 25%) |
| Bank 2 | [25%, 50%) |
| Bank 3 | [50%, 75%) |
| Bank 4 | [75%, 100%] |

本次实验仅处理 Bank 1 的任务。

### Step 2. Identify Error Patterns（E）

逐条分析学生模型的失败轨迹，并遵循以下原则。

1. 定位导致错误答案的具体推理步骤。
2. 对比正确轨迹与失败轨迹，识别关键推理差异。
3. 如果所有轨迹均失败，则依据参考解答进行分析。
4. 将具有相同错误机制的失败轨迹进行聚合。
5. 同一条失败轨迹可以包含多个独立的错误模式。
6. 同一个错误传播产生的后续错误不重复统计。
7. 不预设错误模式的数量。
8. 不对缺乏充分证据的错误原因进行猜测。

### Step 3. Extract Experience Knowledge（E）

针对每一种聚合后的错误模式，提取以下七项信息。

#### ① Error Type（错误类型）

`error_type`

使用简洁、明确的名称描述错误类型。

#### ② Failure Ratio（错误占比）

`failure_ratio`

计算该错误模式在全部失败轨迹中的出现比例。

\[
r_i=\frac{|\{\tau_j\in T_{fail}:e_i\in\tau_j\}|}
{|T_{fail}|}
\]

其中：

- \(T_{fail}\) 表示全部失败轨迹的集合。
- \(\tau_j\) 表示第 \(j\) 条失败轨迹。
- \(e_i\) 表示第 \(i\) 种错误模式。
- \(r_i\) 表示第 \(i\) 种错误模式的出现比例。

每条轨迹中相同错误最多统计一次。不同错误模式允许重叠，因此比例之和可以超过 100%。

#### ③ Error Principle（错误原理）

`error_principle`

归纳学生模型错误推理背后的逻辑规律，解释其采用了什么错误规则，以及该规则为什么会失效。

#### ④ Error Triple（错误三元组）

`error_triple`

将错误机制抽象为结构化三元组。

\[
\langle Condition,\ Wrong\ Action,\ Consequence\rangle
\]

- **Condition**：触发该错误的条件。
- **Wrong Action**：学生模型采取的错误操作。
- **Consequence**：该错误操作导致的直接后果。

#### ⑤ Missing Skill（缺失能力）

`missing_skill`

识别学生模型可能缺失或掌握不稳定的具体推理能力。

#### ⑥ Correct Strategy（正确策略）

`correct_strategy`

提取解决该类问题的通用正确推理策略，使其能够应用于具有相同推理要求的新问题。

#### ⑦ Verification Rule（验证规则）

`verification_rule`

提取能够检测该错误的验证规则，明确如何判断推理过程及计算结果是否正确。

### Step 4. Extract Learning Feedback（F）

根据已有的训练反馈记录填写 F。

- 如果当前为初始阶段，将 F 初始化为空数组。
- 如果已经存在历史训练反馈，则完整保留已有记录。
- 不得虚构训练结果、准确率提升或能力变化。

## 5. Knowledge Generalization Constraints（知识泛化约束）

提取过程中必须遵循以下约束。

1. 提取的经验应具有跨问题、跨场景的可迁移性。
2. 避免依赖原题中的具体人物、数值和特定背景。
3. 保留导致错误的核心逻辑关系。
4. 避免“仔细阅读题目”“认真进行计算”等空泛建议。
5. 不得根据单次任务表现断言模型完全缺失某项能力。
6. 不生成新的训练题目。
7. 不添加额外的 Memory 字段。

## 6. Output Format（输出格式）

严格按照以下 JSON 结构输出完整 Memory。以下数值仅为格式示意。

```json
{
  "memory_id": "gsm8k_train_0",
  "task_id": 0,
  "C": {
    "model": "Qwen2.5-3B-Instruct",
    "rollout_num": 32,
    "correct_num": 0,
    "failure_num": 32,
    "accuracy": 0.0,
    "bank": 1
  },
  "E": {
    "error_pattern_num": 1,
    "error_patterns": [
      {
        "error_type": "",
        "failure_ratio": 1.0,
        "error_principle": "",
        "error_triple": [
          "Condition",
          "Wrong Action",
          "Consequence"
        ],
        "missing_skill": "",
        "correct_strategy": "",
        "verification_rule": ""
      }
    ]
  },
  "F": []
}
```

仅返回符合上述结构的合法 JSON 对象，不输出额外解释、分析过程或其他内容。
