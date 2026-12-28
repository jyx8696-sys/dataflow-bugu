from __future__ import annotations

import json
from typing import Any


STAGE_REQUIRED_FIELDS: dict[str, tuple[str, ...]] = {
    "pretrain": ("text", "source", "category", "license", "lineage"),
    "qa": ("question", "answer", "lineage"),
    "cot": ("question", "reasoning", "answer", "lineage"),
    "agent": ("instruction", "steps", "final_answer", "lineage"),
}

PLACEHOLDER_TOKENS = ("TODO", "TBD", "待补充", "占位")


def safe_divide(numerator: int | float, denominator: int | float) -> float:
    if denominator == 0:
        return 0.0
    return numerator / denominator


def _has_value(value: Any) -> bool:
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, dict, tuple, set)):
        return bool(value)
    return value is not None


def is_compliant(item: dict[str, Any]) -> bool:
    lineage = item.get("lineage")
    if not isinstance(lineage, dict):
        return False
    required_lineage = ("original_id", "source", "license", "category")
    if not all(_has_value(lineage.get(field)) for field in required_lineage):
        return False
    return str(lineage.get("license", "")).upper() not in {"UNKNOWN", "NONE"}


def is_complete(item: dict[str, Any]) -> bool:
    stage = str(item.get("stage", ""))
    required = STAGE_REQUIRED_FIELDS.get(stage, ())
    return all(_has_value(item.get(field)) for field in required)


def is_consistent(item: dict[str, Any]) -> bool:
    serialized = json.dumps(item, ensure_ascii=False).casefold()
    if any(token.casefold() in serialized for token in PLACEHOLDER_TOKENS):
        return False
    stage = item.get("stage")
    if stage in {"qa", "cot"}:
        return _has_value(item.get("answer"))
    if stage == "agent":
        return _has_value(item.get("final_answer"))
    return _has_value(item.get("text"))


def missing_keywords(item: dict[str, Any]) -> list[str]:
    stage = str(item.get("stage", ""))
    if stage == "agent":
        output_text = str(item.get("final_answer", ""))
    elif stage in {"qa", "cot"}:
        output_text = str(item.get("answer", ""))
    else:
        return []

    lowered = output_text.casefold()
    return [
        str(keyword)
        for keyword in item.get("expected_keywords", [])
        if str(keyword).casefold() not in lowered
    ]


def is_task_success(item: dict[str, Any]) -> bool:
    stage = item.get("stage")
    if stage == "qa":
        return _has_value(item.get("answer")) and not missing_keywords(item)
    if stage == "cot":
        reasoning = item.get("reasoning", [])
        return (
            isinstance(reasoning, list)
            and len(reasoning) >= 2
            and _has_value(item.get("answer"))
            and not missing_keywords(item)
        )
    if stage == "agent":
        steps = item.get("steps", [])
        return (
            isinstance(steps, list)
            and len(steps) >= 1
            and _has_value(item.get("final_answer"))
            and not missing_keywords(item)
        )
    return False


def collect_badcases(
    datasets: dict[str, list[dict[str, Any]]],
) -> list[dict[str, Any]]:
    badcases: list[dict[str, Any]] = []

    for stage, items in datasets.items():
        for item in items:
            issues: list[str] = []
            if not is_compliant(item):
                issues.append("compliance_failed")
            if not is_complete(item):
                issues.append("completeness_failed")
            if not is_consistent(item):
                issues.append("consistency_failed")

            missing: list[str] = []
            if stage in {"qa", "cot", "agent"}:
                missing = missing_keywords(item)
                if not is_task_success(item):
                    issues.append("task_success_failed")
                if missing:
                    issues.append("missing_keywords")

            if issues:
                badcases.append(
                    {
                        "stage": stage,
                        "id": item.get("id", "<missing-id>"),
                        "issues": issues,
                        "missing_keywords": missing,
                        "lineage": item.get("lineage", {}),
                    }
                )

    return badcases


def evaluate(
    *,
    input_records: list[dict[str, Any]],
    kept_records: list[dict[str, Any]],
    datasets: dict[str, list[dict[str, Any]]],
    rejected_records: list[dict[str, Any]],
    exact_duplicates: list[dict[str, Any]],
    near_duplicates: list[dict[str, Any]],
    target_categories: list[str],
    badcases: list[dict[str, Any]],
    success_threshold: float = 0.95,
) -> dict[str, Any]:
    all_items = [
        item for stage_items in datasets.values() for item in stage_items
    ]
    task_items = [
        item
        for stage in ("qa", "cot", "agent")
        for item in datasets.get(stage, [])
    ]

    compliant_count = sum(is_compliant(item) for item in all_items)
    complete_count = sum(is_complete(item) for item in all_items)
    consistent_count = sum(is_consistent(item) for item in all_items)
    accurate_count = sum(is_task_success(item) for item in task_items)

    stage_counts = {
        stage: len(items) for stage, items in datasets.items()
    }
    stage_success_counts: dict[str, int] = {}
    stage_success_rates: dict[str, float] = {}
    for stage in ("qa", "cot", "agent"):
        items = datasets.get(stage, [])
        success_count = sum(is_task_success(item) for item in items)
        stage_success_counts[stage] = success_count
        stage_success_rates[stage] = round(
            safe_divide(success_count, len(items)), 4
        )

    duplicate_count = len(exact_duplicates) + len(near_duplicates)
    duplicate_rate = safe_divide(duplicate_count, len(input_records))
    accuracy_rate = safe_divide(accurate_count, len(task_items))

    hit_categories = sorted({record["category"] for record in kept_records})
    targets = (
        sorted(set(target_categories))
        if target_categories
        else list(hit_categories)
    )
    hit_targets = [category for category in targets if category in hit_categories]
    missing_categories = [
        category for category in targets if category not in hit_categories
    ]
    category_coverage = safe_divide(len(hit_targets), len(targets))

    issues: list[str] = []
    if rejected_records:
        issues.append(
            f"{len(rejected_records)} 条输入记录被过滤，需要复核过滤规则和源数据质量。"
        )
    if exact_duplicates:
        issues.append(
            f"移除了 {len(exact_duplicates)} 条精确重复记录。"
        )
    if near_duplicates:
        issues.append(
            f"移除了 {len(near_duplicates)} 条近似重复记录。"
        )
    if missing_categories:
        issues.append(
            "类别覆盖不足，缺少目标类别："
            + ", ".join(missing_categories)
            + "。"
        )
    if accuracy_rate < success_threshold:
        issues.append(
            f"任务成功率为 {accuracy_rate * 100:.1f}%，低于阈值 "
            f"{success_threshold * 100:.0f}%，发现 {len(badcases)} 条 Badcase。"
        )
    if safe_divide(compliant_count, len(all_items)) < 1.0:
        issues.append("存在缺少来源或许可信息的样本，需要补充数据血缘。")

    feedback: list[dict[str, str]] = []
    if badcases:
        feedback.append(
            {
                "trigger": "任务成功样本不足",
                "action": "回退或重写 Badcase 对应的低质量样本，补充缺失信息后重新评估。",
            }
        )
    if rejected_records:
        feedback.append(
            {
                "trigger": "存在过滤样本",
                "action": "复核短文本和噪声样本，确认是否存在误过滤，并补充合格来源。",
            }
        )
    if exact_duplicates or near_duplicates:
        feedback.append(
            {
                "trigger": "存在重复样本",
                "action": "保留首个可追溯版本，记录重复来源并更新去重阈值。",
            }
        )
    if missing_categories:
        feedback.append(
            {
                "trigger": "类别覆盖不足",
                "action": "优先补采缺失类别，避免训练数据配比失衡。",
            }
        )
    if not feedback:
        feedback.append(
            {
                "trigger": "未发现阻断问题",
                "action": "保持当前处理流程，继续扩增合成样本并定期抽检。",
            }
        )

    return {
        "summary": {
            "input_records": len(input_records),
            "kept_records": len(kept_records),
            "filtered_records": len(rejected_records),
            "exact_duplicates_removed": len(exact_duplicates),
            "near_duplicates_removed": len(near_duplicates),
            "duplicate_count": duplicate_count,
            "duplicate_rate": round(duplicate_rate, 4),
            "accurate_task_count": accurate_count,
            "task_count": len(task_items),
            "accuracy_rate": round(accuracy_rate, 4),
            "target_category_count": len(targets),
            "hit_category_count": len(hit_targets),
            "category_coverage": round(category_coverage, 4),
            "badcase_count": len(badcases),
        },
        "dimensions": {
            "compliance_rate": round(
                safe_divide(compliant_count, len(all_items)), 4
            ),
            "completeness_rate": round(
                safe_divide(complete_count, len(all_items)), 4
            ),
            "consistency_rate": round(
                safe_divide(consistent_count, len(all_items)), 4
            ),
            "accuracy_rate": round(accuracy_rate, 4),
            "duplicate_rate": round(duplicate_rate, 4),
            "category_coverage": round(category_coverage, 4),
        },
        "stage_counts": stage_counts,
        "stage_success_counts": stage_success_counts,
        "stage_success_rates": stage_success_rates,
        "target_categories": targets,
        "hit_categories": hit_categories,
        "missing_categories": missing_categories,
        "issues": issues,
        "feedback": feedback,
        "rejected_records": rejected_records,
        "exact_duplicates": exact_duplicates,
        "near_duplicates": near_duplicates,
    }
