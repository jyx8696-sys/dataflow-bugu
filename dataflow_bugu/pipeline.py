from __future__ import annotations

import copy
import hashlib
import json
import re
import unicodedata
from pathlib import Path
from typing import Any, Iterable


REQUIRED_RECORD_FIELDS = (
    "id",
    "source",
    "license",
    "category",
    "title",
    "content",
)

TASK_STAGES = ("qa", "cot", "agent")


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSONL at {path}:{line_number}") from exc
            if not isinstance(value, dict):
                raise ValueError(f"Expected a JSON object at {path}:{line_number}")
            records.append(value)
    return records


def write_jsonl(path: Path, records: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False))
            handle.write("\n")


def load_config(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def normalize_text(value: str) -> str:
    text = unicodedata.normalize("NFKC", value or "")
    text = "".join(
        char if char.isprintable() or char in "\n\t" else " " for char in text
    )
    return re.sub(r"\s+", " ", text).strip()


def _normalize_value(value: Any) -> Any:
    if isinstance(value, str):
        return normalize_text(value)
    if isinstance(value, list):
        return [_normalize_value(item) for item in value]
    if isinstance(value, dict):
        return {key: _normalize_value(item) for key, item in value.items()}
    return value


def normalize_record(record: dict[str, Any]) -> dict[str, Any]:
    item = copy.deepcopy(record)
    for field in REQUIRED_RECORD_FIELDS:
        item[field] = normalize_text(str(item.get(field, "")))
    item["category"] = item["category"].lower()

    for stage in TASK_STAGES:
        entries = item.get(stage, [])
        if not isinstance(entries, list):
            entries = []
        item[stage] = [
            _normalize_value(entry) for entry in entries if isinstance(entry, dict)
        ]

    target_stages = item.get("target_stages", [])
    if not isinstance(target_stages, list):
        target_stages = []
    item["target_stages"] = [
        normalize_text(str(stage)).lower()
        for stage in target_stages
        if normalize_text(str(stage))
    ]
    return item


def filter_records(
    records: Iterable[dict[str, Any]],
    *,
    min_chars: int,
    max_chars: int,
    banned_phrases: Iterable[str] = (),
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    kept: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    normalized_banned = [
        normalize_text(phrase).casefold() for phrase in banned_phrases if phrase
    ]

    for raw_record in records:
        record = normalize_record(raw_record)
        reasons: list[str] = []

        missing_fields = [
            field for field in REQUIRED_RECORD_FIELDS if not record.get(field)
        ]
        if missing_fields:
            reasons.append(f"missing_fields:{','.join(missing_fields)}")

        content = record.get("content", "")
        if len(content) < min_chars:
            reasons.append(f"too_short:{len(content)}")
        if len(content) > max_chars:
            reasons.append(f"too_long:{len(content)}")

        lowered_content = content.casefold()
        if any(phrase in lowered_content for phrase in normalized_banned):
            reasons.append("contains_banned_phrase")

        if reasons:
            rejected.append(
                {
                    "id": record.get("id") or "<missing-id>",
                    "source": record.get("source", ""),
                    "reasons": reasons,
                }
            )
        else:
            kept.append(record)

    return kept, rejected


def exact_deduplicate(
    records: Iterable[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    kept: list[dict[str, Any]] = []
    duplicates: list[dict[str, Any]] = []
    seen: dict[str, str] = {}

    for record in records:
        digest = hashlib.sha256(
            record["content"].casefold().encode("utf-8")
        ).hexdigest()
        if digest in seen:
            duplicates.append(
                {
                    "method": "exact",
                    "duplicate_id": record["id"],
                    "duplicate_of": seen[digest],
                }
            )
        else:
            seen[digest] = record["id"]
            kept.append(record)

    return kept, duplicates


def _char_ngrams(text: str, size: int = 3) -> set[str]:
    normalized = normalize_text(text).casefold()
    if len(normalized) <= size:
        return {normalized} if normalized else set()
    return {normalized[index : index + size] for index in range(len(normalized) - size + 1)}


def jaccard_similarity(left: set[str], right: set[str]) -> float:
    if not left and not right:
        return 1.0
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


def near_deduplicate(
    records: Iterable[dict[str, Any]],
    *,
    threshold: float = 0.9,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    kept: list[dict[str, Any]] = []
    kept_ngrams: list[set[str]] = []
    duplicates: list[dict[str, Any]] = []

    for record in records:
        grams = _char_ngrams(record["content"])
        best_match: tuple[str, float] | None = None

        for previous, previous_grams in zip(kept, kept_ngrams):
            similarity = jaccard_similarity(grams, previous_grams)
            if best_match is None or similarity > best_match[1]:
                best_match = (previous["id"], similarity)

        if best_match is not None and best_match[1] >= threshold:
            duplicates.append(
                {
                    "method": "near",
                    "duplicate_id": record["id"],
                    "duplicate_of": best_match[0],
                    "similarity": round(best_match[1], 4),
                }
            )
        else:
            kept.append(record)
            kept_ngrams.append(grams)

    return kept, duplicates


def build_datasets(
    records: Iterable[dict[str, Any]],
) -> dict[str, list[dict[str, Any]]]:
    datasets: dict[str, list[dict[str, Any]]] = {
        "pretrain": [],
        "qa": [],
        "cot": [],
        "agent": [],
    }

    for record in records:
        lineage = {
            "original_id": record["id"],
            "source": record["source"],
            "license": record["license"],
            "category": record["category"],
        }

        datasets["pretrain"].append(
            {
                "id": f"{record['id']}:pretrain",
                "stage": "pretrain",
                "text": f"{record['title']}\n{record['content']}",
                "source": record["source"],
                "category": record["category"],
                "license": record["license"],
                "lineage": dict(lineage),
            }
        )

        for index, entry in enumerate(record.get("qa", [])):
            datasets["qa"].append(
                {
                    "id": f"{record['id']}:qa:{index}",
                    "stage": "qa",
                    "question": entry.get("question", ""),
                    "answer": entry.get("answer", ""),
                    "expected_keywords": entry.get("expected_keywords", []),
                    "lineage": dict(lineage),
                }
            )

        for index, entry in enumerate(record.get("cot", [])):
            datasets["cot"].append(
                {
                    "id": f"{record['id']}:cot:{index}",
                    "stage": "cot",
                    "question": entry.get("question", ""),
                    "reasoning": list(entry.get("reasoning", [])),
                    "answer": entry.get("answer", ""),
                    "expected_keywords": entry.get("expected_keywords", []),
                    "lineage": dict(lineage),
                }
            )

        for index, entry in enumerate(record.get("agent", [])):
            datasets["agent"].append(
                {
                    "id": f"{record['id']}:agent:{index}",
                    "stage": "agent",
                    "instruction": entry.get("instruction", ""),
                    "steps": copy.deepcopy(entry.get("steps", [])),
                    "final_answer": entry.get("final_answer", ""),
                    "expected_keywords": entry.get("expected_keywords", []),
                    "lineage": dict(lineage),
                }
            )

    return datasets
