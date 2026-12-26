# 实验索引

[逐题对照](../../reports/index.html) · [汇总 CSV](../../reports/experiments.csv) · [配对统计](../../reports/metrics.json)

| 实验 | 数据 | 题数 | 学习率 | 正确 / 1,319 | 准确率 |
|---|---|---:|---|---:|---:|
| [Exp00](exp00_base/result.json) | 原始底座 | 0 | — | 1,129 | 85.60% |
| [Exp01](exp01_synthetic_b23/result.json) | 合成题 + Bank 2、3 | 727 | 1e-4 | 909 | 68.92% |
| [Exp02](exp02_synthetic_b123/result.json) | 合成题 + Bank 1、2、3 | 803 | 1e-4 | 898 | 68.08% |
| [Exp03](exp03_full_lr1e4/result.json) | 全量原题 | 7,473 | 1e-4 | 885 | 67.10% |
| [Exp04](exp04_full_lr1e5/result.json) | 全量原题 | 7,473 | 1e-5 | 918 | 69.60% |

各目录中的 `config.yaml` 记录实验名和训练参数，`logs/` 保存原始日志，`test/` 保存原始回答，`result.json` 是统一数值规则下的评测摘要。Exp00 使用原始底座，未生成适配器。Exp01 至 Exp04 的 `model/` 是最后一轮 LoRA 权重，`records/` 含训练顺序、逐步指标及权重摘要。Exp01、Exp02 原来由同一批作业完成，日志会包含两组记录。

五组均在同一批测试题上每题贪心生成一次。底座最早的简单解析记录为 940 题，复核显式终答标记后为 1,129 题。对比页对所有模型一致使用后者的规则。未按特定题号修改得分。两组全量实验在固定随机种子下仅改变峰值学习率。原始训练和测试结果保留在 原工作区内。

## 权重位置

每项实验的 `records/epoch-1/` 保存第一轮适配器，`model/` 保存第二轮适配器。每个目录都含有 `adapter_config.json` 和 `adapter_model.safetensors`。配合原始 Qwen2.5-3B-Instruct 使用。`records/done.json` 内有逐轮 SHA-256 和损失值，`logs/` 保存该实验日志，`test/` 保存逐题回答。

| 实验 | 第 1 轮 | 第 2 轮 | 训练与评测日志 |
|---|---|---|---|
| Exp01 | [epoch 1](exp01_synthetic_b23/records/epoch-1/) | [epoch 2](exp01_synthetic_b23/model/) | [日志](exp01_synthetic_b23/logs/) |
| Exp02 | [epoch 1](exp02_synthetic_b123/records/epoch-1/) | [epoch 2](exp02_synthetic_b123/model/) | [日志](exp02_synthetic_b123/logs/) |
| Exp03 | [epoch 1](exp03_full_lr1e4/records/epoch-1/) | [epoch 2](exp03_full_lr1e4/model/) | [日志](exp03_full_lr1e4/logs/) |
| Exp04 | [epoch 1](exp04_full_lr1e5/records/epoch-1/) | [epoch 2](exp04_full_lr1e5/model/) | [日志](exp04_full_lr1e5/logs/) |
