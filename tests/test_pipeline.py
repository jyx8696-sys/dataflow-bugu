from __future__ import annotations

import unittest

from dataflow_bugu.pipeline import (
    build_datasets,
    exact_deduplicate,
    filter_records,
    near_deduplicate,
    normalize_text,
)


def make_record(record_id: str, content: str) -> dict:
    return {
        "id": record_id,
        "source": "synthetic:test",
        "license": "CC0-1.0",
        "category": "irrigation",
        "title": "测试样本",
        "content": content,
        "qa": [
            {
                "question": "问题是什么？",
                "answer": "浅水层和晒田。",
                "expected_keywords": ["浅水", "晒田"],
            }
        ],
        "cot": [
            {
                "question": "如何推理？",
                "reasoning": ["判断阶段", "记录结果"],
                "answer": "保持浅水并分次晒田。",
                "expected_keywords": ["浅水", "晒田"],
            }
        ],
        "agent": [
            {
                "instruction": "执行巡查。",
                "steps": [{"tool": "field.inspect", "observation": "田面有浅水。"}],
                "final_answer": "记录浅水情况并安排晒田。",
                "expected_keywords": ["浅水", "晒田"],
            }
        ],
    }


class PipelineTests(unittest.TestCase):
    def test_normalize_text(self) -> None:
        self.assertEqual(normalize_text(" Ａ  B\nC "), "A B C")

    def test_filter_records_rejects_short_content(self) -> None:
        good = make_record(
            "good",
            "合成示例：水稻分蘖期宜保持浅水层，群体过旺时分次晒田并记录。",
        )
        short = make_record("short", "过短示例。")
        kept, rejected = filter_records(
            [good, short],
            min_chars=25,
            max_chars=2000,
            banned_phrases=["TODO"],
        )
        self.assertEqual([item["id"] for item in kept], ["good"])
        self.assertEqual(rejected[0]["id"], "short")
        self.assertTrue(rejected[0]["reasons"][0].startswith("too_short"))

    def test_exact_deduplicate(self) -> None:
        content = "合成示例：水稻分蘖期宜保持浅水层，群体过旺时分次晒田并记录。"
        first = make_record("first", content)
        second = make_record("second", content)
        kept, duplicates = exact_deduplicate([first, second])
        self.assertEqual([item["id"] for item in kept], ["first"])
        self.assertEqual(duplicates[0]["duplicate_id"], "second")
        self.assertEqual(duplicates[0]["duplicate_of"], "first")

    def test_near_deduplicate(self) -> None:
        first = make_record(
            "first",
            "合成示例：水稻分蘖期宜保持浅水层，群体过旺时可分次晒田，灌水后观察根系与田间长势，并记录天气和用水量。",
        )
        second = make_record(
            "second",
            "合成示例：水稻分蘖期宜保持浅水层；群体过旺时可分次晒田，灌水后观察根系与田间长势，并记录天气和用水量。",
        )
        kept, duplicates = near_deduplicate([first, second], threshold=0.88)
        self.assertEqual([item["id"] for item in kept], ["first"])
        self.assertEqual(duplicates[0]["duplicate_id"], "second")

    def test_build_datasets_preserves_lineage(self) -> None:
        record = make_record(
            "sample-1",
            "合成示例：水稻分蘖期宜保持浅水层，群体过旺时分次晒田并记录。",
        )
        datasets = build_datasets([record])
        self.assertEqual(
            {stage: len(items) for stage, items in datasets.items()},
            {"pretrain": 1, "qa": 1, "cot": 1, "agent": 1},
        )
        self.assertEqual(datasets["qa"][0]["lineage"]["original_id"], "sample-1")
        self.assertEqual(datasets["qa"][0]["lineage"]["source"], "synthetic:test")


if __name__ == "__main__":
    unittest.main()
