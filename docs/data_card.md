# 数据卡

## 数据集

- 名称：dataflow-bugu synthetic agricultural seeds
- 版本：0.2.0
- 生成文件：`data/synthetic/seeds_100k.jsonl`
- 仓库轻量样本：`data/synthetic/seeds.jsonl`（70 条，用于快速验证）
- 默认规模：约 10 万条输入记录，实际条数在 96,000–104,000 之间随机确定
- 语言：中文
- 许可：CC0-1.0

## 数据来源

所有记录均为合成编写，用于演示农业领域大模型数据合成流程。随机生成器会将 20 个农业场景与 3 种作业视角打乱组合，并随机加入批次、示例片区、地块、采集日期、复核轮次和观察员等合成上下文。重复样本、短文本和 Badcase 的数量及位置也由随机种子控制。记录中的 `source_url` 使用 `.invalid` 保留域名，不对应真实来源。

## 字段

| 字段 | 说明 |
| --- | --- |
| `id` | 合成样本唯一标识 |
| `source` | 合成来源标记 |
| `source_url` | 虚构来源地址，仅用于血缘演示 |
| `license` | 数据许可 |
| `collected_at` | 示例采集日期 |
| `category` | 农业领域类别 |
| `title` | 标题 |
| `content` | 连续语料 |
| `qa` | 指令问答样本 |
| `cot` | 思维链格式样本 |
| `agent` | Agent 轨迹样本 |

## 目标类别

`crop_management`、`data_quality`、`irrigation`、`livestock`、`pest_control`、`policy_compliance`、`postharvest`、`safe_use`、`soil_health`、`weather_risk`。

## 使用范围

适合用于演示数据清洗、去重、格式转换、质量评估和 Badcase 反馈闭环，不适合作为真实农业决策依据，也不适合直接用于生产模型训练。

## 已知限制

- 仓库只提交 70 条轻量样本，约 10 万条随机数据需在本地运行生成器获得。
- 任务成功率使用关键词规则代理评估，不能替代人工抽检或真实模型评测。
- 数据内容为合成示例，不提供具体农药、药剂或农艺操作剂量。
