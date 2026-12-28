# dataflow-bugu

农业领域大模型数据合成、质量评估与反馈迭代示例。

> 本项目是个人学习和作品展示用的脱敏复现，完全使用合成数据，不代表任何公司或商业项目，也不包含公司内部代码、数据、提示词或评测结果。

## 项目目标

本项目用一套不依赖第三方库的 Python 流水线，演示如何把农业领域原始文档转换为可追溯的训练数据资产：

1. 多源数据接入、规范编码和来源标记。
2. 噪声、长度和占位内容过滤。
3. 精确去重与近似的字符 n-gram 去重。
4. 按预训练、QA、CoT 和 Agent 阶段转换数据。
5. 评估合规、准确、完整、一致、去重和类别覆盖。
6. 根据 Badcase 生成回退、补采和配比调整建议。

合成数据生成器基于 20 个农业场景和田间巡查、技术复核、数据入库 3 种作业视角，默认围绕 10 万条规模随机生成输入。实际条数在 96,000–104,000 之间浮动，批次、示例片区、地块、采集日期、观察员、场景顺序、重复样本和 Badcase 的注入位置均由随机种子控制。

为避免把数百 MB 的生成结果提交到 Git 仓库，仓库随附 [data/synthetic/seeds.jsonl](data/synthetic/seeds.jsonl) 作为 70 条轻量验证样本；完整数据可在本地按下方命令生成。使用同一个 `--seed` 可以复现同一批随机数据。所有样本均使用 `.invalid` 域名标记来源，不对应真实网站或农业建议。

## 流水线

```mermaid
flowchart LR
    A[合成原始文档] --> B[规范编码与字段校验]
    B --> C[长度和噪声过滤]
    C --> D[精确去重]
    D --> E[近似去重]
    E --> F[阶段格式转换]
    F --> G[质量评估与 Badcase]
    G --> H[反馈迭代建议]
```

## 快速开始

环境要求：Python 3.10 或更高版本，不需要安装第三方依赖。

在仓库根目录运行：

```powershell
python -m dataflow_bugu.cli --input data/synthetic/seeds.jsonl --config configs/demo.json --output-dir examples/output
```

运行测试：

```powershell
python -m unittest discover -s tests -v
```

随机生成约 10 万条合成数据：

```powershell
python tools/generate_synthetic_seeds.py --seed 202607 --output data/synthetic/seeds_100k.jsonl
python -m dataflow_bugu.cli --input data/synthetic/seeds_100k.jsonl --config configs/demo.json --output-dir examples/output_100k
```

如果只需要固定条数，可额外传入 `--target-records`。

## 示例结果

默认随机配置的结果大致范围：

| 指标 | 结果 |
| --- | ---: |
| 输入记录 | 约 100,000（96,000–104,000） |
| 保留记录 | 约 94,000–102,000 |
| 过滤记录 | 约 150–260 |
| 精确重复移除 | 约 800–1,250 |
| 近似重复移除 | 约 800–1,250 |
| 重复率 | 约 1.6%–2.4% |
| 目标类别 | 10 |
| 各阶段样本数（pretrain / QA / CoT / Agent） | 约 94,000–102,000 |
| 任务准确率 | 约 95.5% |
| 类别覆盖率 | 100.00% |
| Badcase 数量 | 约 13,000 |

仓库内置的 [examples/output](examples/output) 是使用 70 条轻量 seeds 跑出的快速验证结果；执行上面的 10 万条命令后，完整结果会写入 `examples/output_100k/`，该目录和生成的大文件默认不提交到 Git。输出文件包括：

- `pretrain.jsonl`：连续语料格式。
- `qa.jsonl`：指令问答格式。
- `cot.jsonl`：包含推理步骤的思维链格式。
- `agent.jsonl`：包含工具调用轨迹的 Agent 格式。
- `badcases.jsonl`：低质量样本及其来源信息。
- `quality_report.json`：机器可读的质量报告。
- `quality_report.md`：便于在 GitHub 上查看的质量报告。

## 评估口径

- 准确率 = 任务成功样本数 / 任务样本总数。
- 重复率 = 精确或近似重复样本数 / 输入样本总数。
- 类别覆盖率 = 命中目标类别数 / 目标类别总数。
- 合规率、完整率、一致率是规则代理指标，真实项目应结合人工抽检和 LLM-as-a-Judge。
- 质量反馈以“分任务评测 + Badcase 分析”为入口，输出回退样本、补充类别和检查配比等动作。

详细说明见 [评估规则](docs/evaluation_rubric.md) 和 [LLM-as-a-Judge 模板](prompts/llm_judge.md)。

## 项目结构

```text
dataflow-bugu/
├─ configs/
│  └─ demo.json
├─ data/
│  └─ synthetic/
│     └─ seeds.jsonl
├─ dataflow_bugu/
│  ├─ cli.py
│  ├─ evaluation.py
│  ├─ pipeline.py
│  ├─ reporting.py
│  └─ runner.py
├─ docs/
│  ├─ data_card.md
│  └─ evaluation_rubric.md
├─ examples/
│  └─ output/
├─ prompts/
│  └─ llm_judge.md
├─ tests/
│  ├─ test_end_to_end.py
│  ├─ test_generator.py
│  └─ test_pipeline.py
├─ tools/
│  └─ generate_synthetic_seeds.py
├─ DATA_LICENSE.md
├─ LICENSE
└─ pyproject.toml
```

## 已知限制

- 当前只使用合成数据，结果不代表真实农业语料或生产环境效果。
- 仓库默认附带 70 条轻量 seeds 便于快速验证；约 10 万条数据由本地生成器产生，不直接提交大文件。
- 准确率使用关键词和结构规则进行代理评估，不等于大模型真实回答质量。
- 当前没有调用外部 LLM，`prompts/llm_judge.md` 只提供可扩展的评审模板。
- 当前示例中的“农业知识”均为合成演示文本，不构成农业技术或用药建议。

## 许可证

代码使用 [MIT License](LICENSE)。`data/synthetic` 下的合成数据使用 [CC0-1.0](DATA_LICENSE.md)。
