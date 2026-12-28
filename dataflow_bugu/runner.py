from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .evaluation import collect_badcases, evaluate
from .pipeline import (
    build_datasets,
    exact_deduplicate,
    filter_records,
    load_config,
    load_jsonl,
    near_deduplicate,
    write_jsonl,
)
from .reporting import render_markdown


def run_pipeline(
    *,
    input_path: Path | str,
    config_path: Path | str,
    output_dir: Path | str,
) -> dict[str, Any]:
    input_path = Path(input_path)
    config_path = Path(config_path)
    output_dir = Path(output_dir)

    config = load_config(config_path)
    input_records = load_jsonl(input_path)

    kept_records, rejected_records = filter_records(
        input_records,
        min_chars=int(config.get("min_content_chars", 25)),
        max_chars=int(config.get("max_content_chars", 2000)),
        banned_phrases=config.get("banned_phrases", []),
    )
    kept_records, exact_duplicates = exact_deduplicate(kept_records)
    kept_records, near_duplicates = near_deduplicate(
        kept_records,
        threshold=float(config.get("near_duplicate_threshold", 0.9)),
    )

    datasets = build_datasets(kept_records)
    badcases = collect_badcases(datasets)
    report = evaluate(
        input_records=input_records,
        kept_records=kept_records,
        datasets=datasets,
        rejected_records=rejected_records,
        exact_duplicates=exact_duplicates,
        near_duplicates=near_duplicates,
        target_categories=list(config.get("target_categories", [])),
        badcases=badcases,
        success_threshold=float(config.get("success_threshold", 0.95)),
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    for stage, items in datasets.items():
        write_jsonl(output_dir / f"{stage}.jsonl", items)
    write_jsonl(output_dir / "badcases.jsonl", badcases)

    (output_dir / "quality_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (output_dir / "quality_report.md").write_text(
        render_markdown(report, badcases),
        encoding="utf-8",
    )

    return {
        "report": report,
        "badcases": badcases,
        "datasets": datasets,
        "output_dir": output_dir,
    }
