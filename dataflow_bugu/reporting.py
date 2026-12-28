from __future__ import annotations

from typing import Any


def _percent(value: float) -> str:
    return f"{value * 100:.1f}%"


def render_markdown(
    report: dict[str, Any],
    badcases: list[dict[str, Any]],
) -> str:
    summary = report["summary"]
    dimensions = report["dimensions"]
    stage_counts = report["stage_counts"]
    stage_rates = report["stage_success_rates"]

    lines = [
        "# 数据质量评估报告",
        "",
        "> 本报告由 `dataflow-bugu` 使用合成数据自动生成，仅用于方法演示，不代表真实业务或生产效果。",
        "",
        "## 数据规模",
        "",
        "| 指标 | 数值 |",
        "| --- | ---: |",
        f"| 输入记录 | {summary['input_records']} |",
        f"| 保留记录 | {summary['kept_records']} |",
        f"| 过滤记录 | {summary['filtered_records']} |",
        f"| 精确重复移除 | {summary['exact_duplicates_removed']} |",
        f"| 近似重复移除 | {summary['near_duplicates_removed']} |",
        f"| Badcase 数量 | {summary['badcase_count']} |",
        "",
        "## 质量维度",
        "",
        "| 维度 | 结果 | 说明 |",
        "| --- | ---: | --- |",
        f"| 合规率 | {_percent(dimensions['compliance_rate'])} | 来源、许可和数据血缘完整 |",
        f"| 完整率 | {_percent(dimensions['completeness_rate'])} | 阶段所需字段非空 |",
        f"| 一致率 | {_percent(dimensions['consistency_rate'])} | 规则代理检查，无占位内容 |",
        f"| 任务准确率 | {_percent(dimensions['accuracy_rate'])} | 任务成功数 / 任务总数 |",
        f"| 重复率 | {_percent(dimensions['duplicate_rate'])} | 重复数 / 输入总数 |",
        f"| 类别覆盖率 | {_percent(dimensions['category_coverage'])} | 命中类别 / 目标类别 |",
        "",
        "## 分阶段结果",
        "",
        "| 阶段 | 样本数 | 成功数 | 成功率 |",
        "| --- | ---: | ---: | ---: |",
    ]

    for stage in ("pretrain", "qa", "cot", "agent"):
        success_count = report["stage_success_counts"].get(stage, "不适用")
        success_rate = (
            _percent(stage_rates[stage])
            if stage in stage_rates
            else "不适用"
        )
        lines.append(
            f"| {stage} | {stage_counts.get(stage, 0)} | "
            f"{success_count} | {success_rate} |"
        )

    lines.extend(
        [
            "",
            "## 指标口径",
            "",
            "- 准确率 = 任务成功样本数 / 任务样本总数。",
            "- 重复率 = 精确或近似重复样本数 / 输入样本总数。",
            "- 类别覆盖率 = 命中目标类别数 / 目标类别总数。",
            "- 当前准确率和一致率使用规则代理计算，真实项目可结合人工抽检和 LLM-as-a-Judge。",
            "",
            "## 问题与反馈",
            "",
        ]
    )

    if report["issues"]:
        lines.extend(f"- {issue}" for issue in report["issues"])
    else:
        lines.append("- 当前未发现阻断问题。")

    lines.extend(
        [
            "",
            "| 触发条件 | 反馈动作 |",
            "| --- | --- |",
        ]
    )
    for item in report["feedback"]:
        lines.append(f"| {item['trigger']} | {item['action']} |")

    lines.extend(
        [
            "",
            "## Badcase 列表",
            "",
        ]
    )

    if badcases:
        lines.extend(
            [
                "| 阶段 | 样本 ID | 问题 | 缺失关键词 |",
                "| --- | --- | --- | --- |",
            ]
        )
        for badcase in badcases:
            issues = ", ".join(badcase["issues"])
            missing = ", ".join(badcase["missing_keywords"]) or "-"
            lines.append(
                f"| {badcase['stage']} | {badcase['id']} | "
                f"{issues} | {missing} |"
            )
    else:
        lines.append("当前没有 Badcase。")

    lines.append("")
    return "\n".join(lines)
