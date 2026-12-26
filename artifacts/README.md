# Qwen2.5-3B-Instruct 实验快照

[数据与采样](data/README.md) · [实验结果、日志和权重](experiments/README.md) · [逐题评测页](../reports/index.html) · [SHA-256 校验清单](manifest.json)

## 读取顺序

1. [原始 GSM8K](data/raw/) 提供问题与标准解答。训练和测试题号分别从 0 开始。
2. [学生回答](data/rollouts/) 保存原始生成文本和题号。[采样与复核日志](data/rollouts/logs/) 来自原作业。
3. [复核依据](data/cleaning/) 保留逐题处理与判分变化。[最终 Bank](data/banks/) 按清洗后的结果划分。[早期复核](intermediate/) 仅供追溯。
4. [教师输出](teacher/) 保存教师返回文本、请求摘要、用量与修订信息。[Memory](data/memories/) 和 [合成题](data/synthetic/) 为最终通过校验的数据。教师返回文本及复核信息不直接用作学生监督目标。
5. [SFT 数据](data/sft/) 对应三种训练配方。[实验记录](experiments/) 按模型保存配置、样本顺序、损失、日志、权重和测试回答。[各阶段对比](comparisons/) 保存已有的分阶段报告。
6. [离线查看工具](readers/) 提供清洗、Memory、分组、出题的 HTML 和工作簿。下载到本地后打开。

## 复核与隐私

运行 `git lfs pull` 获取 8 份适配器，合计 958,412,224 字节。四组权重均为 LoRA 增量，加载底座时使用 `Qwen/Qwen2.5-3B-Instruct`。原始基础模型与中途断点的优化器状态不随快照重复分发。

仓库副本将集群用户的绝对路径替换为相对路径或底座模型名，移除了教师服务的请求和响应标识符。Bank 2、3 的复核配置中底座路径已替换，相关输入摘要随之更新。原始题目、原始学生回答、最终 Memory、出题数据、训练数值和权重保持不变。

项目根目录运行 `python -B main.py verify --full` 可以重放已冻结的清洗流程、核对采样、训练和测试结果。快照的 JSONL、CSV 等文件按原始字节保存，含 Windows 和 Linux 两种换行格式。
