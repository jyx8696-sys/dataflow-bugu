from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from dataflow_bugu.runner import run_pipeline


REPO_ROOT = Path(__file__).resolve().parents[1]


class EndToEndTests(unittest.TestCase):
    def test_synthetic_demo(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir) / "output"
            result = run_pipeline(
                input_path=REPO_ROOT / "data" / "synthetic" / "seeds.jsonl",
                config_path=REPO_ROOT / "configs" / "demo.json",
                output_dir=output_dir,
            )

            summary = result["report"]["summary"]
            self.assertEqual(summary["input_records"], 70)
            self.assertEqual(summary["kept_records"], 60)
            self.assertEqual(summary["filtered_records"], 4)
            self.assertEqual(summary["exact_duplicates_removed"], 3)
            self.assertEqual(summary["near_duplicates_removed"], 3)
            self.assertEqual(summary["accurate_task_count"], 172)
            self.assertEqual(summary["task_count"], 180)
            self.assertEqual(summary["category_coverage"], 1.0)
            self.assertEqual(summary["badcase_count"], 8)
            self.assertEqual(result["badcases"][0]["id"], "syn-007:qa:0")

            for filename in (
                "pretrain.jsonl",
                "qa.jsonl",
                "cot.jsonl",
                "agent.jsonl",
                "badcases.jsonl",
                "quality_report.json",
                "quality_report.md",
            ):
                self.assertTrue((output_dir / filename).is_file(), filename)

            report = json.loads(
                (output_dir / "quality_report.json").read_text(encoding="utf-8")
            )
            self.assertEqual(len(report["near_duplicates"]), 3)
            self.assertGreaterEqual(
                report["near_duplicates"][0]["similarity"], 0.88
            )


if __name__ == "__main__":
    unittest.main()
