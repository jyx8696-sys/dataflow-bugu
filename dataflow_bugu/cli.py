from __future__ import annotations

import argparse
from pathlib import Path
from typing import Sequence

from .runner import run_pipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run the synthetic agricultural data pipeline demo."
    )
    parser.add_argument(
        "--input",
        default="data/synthetic/seeds.jsonl",
        help="Path to the synthetic input JSONL file.",
    )
    parser.add_argument(
        "--config",
        default="configs/demo.json",
        help="Path to the pipeline configuration file.",
    )
    parser.add_argument(
        "--output-dir",
        default="examples/output",
        help="Directory for generated datasets and reports.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    result = run_pipeline(
        input_path=Path(args.input),
        config_path=Path(args.config),
        output_dir=Path(args.output_dir),
    )
    summary = result["report"]["summary"]

    print("dataflow-bugu pipeline completed")
    print(f"input_records={summary['input_records']}")
    print(f"kept_records={summary['kept_records']}")
    print(f"filtered_records={summary['filtered_records']}")
    print(f"duplicate_rate={summary['duplicate_rate']:.2%}")
    print(f"accuracy_rate={summary['accuracy_rate']:.2%}")
    print(f"category_coverage={summary['category_coverage']:.2%}")
    print(f"output_dir={result['output_dir']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
