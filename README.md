# mem-pt · GSM8K 失败样本与 LoRA 实验

本项目用 Qwen2.5-3B-Instruct 在 GSM8K 上采样，分析反复出错的原因，提取任务级 Memory，并据此生成针对性练习。通过 LoRA SFT 和逐题配对评测，观察哪些题由错变对、哪些题由对变错。

[VS Code 工作区](mem-pt.code-workspace) · [训练配置](configs/sft.yaml) · [教师提示词](prompts/) · [命令行入口](main.py)

## 实验数据和模型

[数据索引](artifacts/data/README.md) · [五组实验和权重](artifacts/experiments/README.md) · [逐题判分汇总](reports/experiments.csv) · [完整快照说明](artifacts/README.md)

| 阶段 | 文件 | 内容 |
|---|---|---|
| 原题 | [训练集和测试集](artifacts/data/raw/) | 7,473 道训练题，1,319 道测试题 |
| Rollout | [训练集](artifacts/data/rollouts/train/) · [测试集](artifacts/data/rollouts/test/) | 训练集每题 32 条，共 239,136 条回答 |
| 清洗与 Memory | [Bank](artifacts/data/banks/) · [Memory](artifacts/data/memories/memory.jsonl) · [分组](artifacts/data/memories/groups.json) | 76 条 Memory，417 个题内错误模式，65 个教师分组 |
| 合成与训练 | [合成题](artifacts/data/synthetic/) · [训练集配方](artifacts/data/sft/) | 325 道合成题，3 份训练集 |
| 模型与日志 | [五组记录](artifacts/experiments/) · [各轮对照](artifacts/comparisons/) | 四次 LoRA SFT，每次归档两轮权重 |

## 从 GitHub 克隆后

使用 Python 3.11 或更高版本和 Git LFS。完整获取权重后，历史判分、清洗复核和离线测试不需要 GPU 或 API 密钥。

```bash
git lfs install
git clone https://github.com/XJahiah/mem-pt.git
cd mem-pt
git lfs pull
git lfs fsck
python -B main.py history
python -B main.py verify --full
python -B -m unittest discover -s tests -v
```

新克隆从 `artifacts/` 读取快照。原有工作区继续使用本机 `data/` 和 `experiments/`。后续训练和教师生成始终写入新的 `experiments/<名称>/`，历史权重保持不变。下载后的 [reports/index.html](reports/index.html) 可在浏览器中直接离线打开。

首次配置集群时，复制 [configs/hpc.env.example](configs/hpc.env.example) 为 `configs/hpc.env`，填写自己的 Slurm 账号、环境路径和资源限制，并在 [configs/model.yaml](configs/model.yaml) 中核对底座路径与摘要。已有配置的工作区无需覆盖。教师 API 密钥通过 `OPENAI_API_KEY` 环境变量提供。

## 在已有实验数据的工作区运行

双击本地 `reports/index.html` 即可对比任意两组历史实验。页面支持搜索题号、英文题干，筛选对转错、错转对，查看参考解和原始回答。题号从 0 开始。

在项目根目录的 Windows PowerShell 中，以下命令依次显示历史答对数、检查训练计划、离线核对历史结果。

```powershell
.\scripts\mem.ps1 history
.\scripts\mem.ps1 plan configs/sft.yaml
.\scripts\mem.ps1 verify --full
```

在 HPC3 上执行同一流程可用以下命令。

```bash
cd ~/gsm8k32
source scripts/environment.sh
python -B main.py history
python -B main.py plan configs/sft.yaml
python -B main.py verify --full
python -B -m unittest discover -s tests -v
```

`verify` 检查 Memory、Prompt、合成题、训练文件、样本顺序、学习率、训练损失、适配器摘要和测试判分。`--full` 还会重放两轮清洗、重判 239,136 条训练回答、校验原件和共享历史快照。全程离线，不启动推理或训练。日常只改新实验配置时使用 `plan`。历史校验使用固定的原始 Prompt、输入与预期结果。

## 代码入口

| 阶段 | 入口 | 数据与输出 |
|---|---|---|
| Rollout 和分组 | [generate.py](src/rollout/generate.py) · [score.py](src/rollout/score.py) · [split_bank.py](src/rollout/split_bank.py) | 训练集每题 32 次，测试集一次贪心生成 |
| 数据清洗 | [audit.py](src/cleaning/audit.py) · [clean.py](src/cleaning/clean.py) · [verify.py](src/cleaning/verify.py) | 重判、重放已复核的处理决定、检查 Bank 去重 |
| Memory 提取 | [extract.py](src/memory/extract.py) · [schema.py](src/memory/schema.py) | 每题 32 条原回答，校验 C、E、F |
| 教师分组 | [group.py](src/memory/group.py) | 保留最高频错因及并列项，由教师选择与分组 |
| 出题 | [generate.py](src/generation/generate.py) · [质量检查](src/generation/quality_check.py) · [导出](src/generation/export.py) | 每组 5 题，条件对照保持数字不变 |
| LoRA SFT | [prepare_dataset.py](src/sft/prepare_dataset.py) · [train_lora.py](src/sft/train_lora.py) | 固定数据配方，配置控制超参数，权重独立保存 |
| 评测和对比 | [evaluate.py](src/evaluation/evaluate.py) · [compare.py](src/evaluation/compare.py) · [visualize.py](src/evaluation/visualize.py) | 相同数值提取规则，支持逐题配对 |
| 运行环境 | [HPC3 配置模板](configs/hpc.env.example) · [模型路径](configs/model.yaml) · [提交脚本](scripts/submit.sh) | 作业号由调度器返回，记录到当前实验 |

## 新增一组 SFT 实验

复制 [configs/sft.yaml](configs/sft.yaml) 到新文件，修改 `experiment_name`、`dataset` 和 `training.lr` 等字段。默认模板沿用上次全量 1e-5 的配置，只预览不会占用 GPU。保持新的实验名可避免覆盖旧输出。已使用的实验名只能配合原配置续跑。

| dataset | 组成 | 数量 |
|---|---|---:|
| `synthetic_b23` | 合成题 + Bank 2、3 | 727 |
| `synthetic_b123` | 合成题 + Bank 2、3、1 | 803 |
| `full` | 原始训练集全部题目，含历史错标或暂存题，合成题为 0 | 7,473 |

以下为 HPC3 示例。第一条命令只检查配置和数据，第二条命令才会提交训练和依赖评测。命令中的实验名来自默认配置。

```bash
bash scripts/submit.sh configs/sft.yaml --dry-run
bash scripts/submit.sh configs/sft.yaml --submit
bash scripts/status.sh full_lr1e5_repeat
```

训练和评测默认申请 debug 分区单卡。新结果写入 `experiments/<实验名>/`。训练每 100 步以及未结束的轮次边界保存恢复状态。作业超时或失败后用原配置运行 `bash scripts/submit.sh configs/sft.yaml --resume`。已有训练完成标记时只重新提交未完成的评测。若当前作业仍在运行或已存在结果，脚本停止重复提交。

新实验完成后，可在本地项目根目录执行以下命令。下载只读取指定的远端实验目录，目标目录已存在时停止。已有 SSH 别名为 `hpc3`。

```powershell
$python = "$HOME\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
& $python -B scripts/collect.py full_lr1e5_repeat
.\scripts\mem.ps1 report full_lr1e5_repeat
```

`report` 可附多个新实验名。不带参数时恢复五组历史对照。该命令仅重建 `reports/` 中的 HTML、CSV 和 JSON，不改各实验原始输出。

## 从 Rollout 到训练题

- 复算历史数据可用 `python -B main.py audit` 和 `python -B main.py clean`。后者在临时目录执行原清洗规则，保留题号级复核决定。新采样要重新审核，不能沿用某道旧题的错误下标。
- 新一批 GPU 采样由 `scripts/rollout.sh` 执行。在项目根目录加载 `source scripts/environment.sh` 后，按实际可用时限运行 `sbatch -A "$ACCOUNT" -p "$PARTITION" --qos="$QOS" --time=00:30:00 scripts/rollout.sh rollout_trial train`。改成 `test` 即可对底座每题生成一次。长任务按分片保存，前一作业结束后使用相同名称和参数可跳过已完成分片。
- 以下三条命令只生成提示词，位置在 `experiments/teacher_preview/teacher/prompts/`。提取使用 Bank 1 清洗后的完整回答。分组和出题可独立使用已批准的 Memory 和分组。若使用本次新生成的上游数据，需先完成对应批次。

```bash
python -B main.py memory teacher_preview --select 15
python -B main.py group teacher_preview
python -B main.py generate teacher_preview --select G15
```

仅显式添加 `--send` 才会请求付费教师 API。移除 `--select` 将处理全部任务。认证信息从环境变量读取，保留原有 Windows 用户变量读取方式。密钥不进入配置。新请求使用独立实验名，原始响应先缓存，再校验。完整出题批次导出为 `candidate-sft.jsonl`，需另做题意、计算和对照条件审核。历史 325 题专用的数值验算只覆盖该批题目。新题不会自动替换历史训练集。

## 运行环境与边界

离线流程使用 Python 3.11 或更高版本。内置 YAML 文件使用 YAML 1.2 兼容的 JSON 写法，Python 标准库即可读取。自定义缩进式 YAML 需 PyYAML。HPC3 直接复用现有环境，无需重装。[依赖清单](requirements.txt) 记录 GPU 环境版本。登录节点可做离线复核，实际模型运行需要 GPU 节点。

快照来自已经完成的实验，打包过程没有重新训练或调用教师 API。配置中的 `~/mem-pt2/assets/base_model` 仅指原 Qwen 底座资产，训练和评测读取当前项目代码。
