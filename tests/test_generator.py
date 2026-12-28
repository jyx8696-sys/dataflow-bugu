from __future__ import annotations

import unittest

from tools.generate_synthetic_seeds import (
    DEFAULT_TARGET_RECORDS,
    generate_records,
    plan_record_counts,
)


class SyntheticGeneratorTests(unittest.TestCase):
    def test_standard_plan(self) -> None:
        plan = plan_record_counts(DEFAULT_TARGET_RECORDS)
        self.assertEqual(plan["target_records"], 100_000)
        self.assertEqual(plan["base_records"], 97_800)
        self.assertEqual(plan["exact_duplicates"], 1_000)
        self.assertEqual(plan["near_duplicates"], 1_000)
        self.assertEqual(plan["short_records"], 200)

    def test_generate_records_with_unique_ids(self) -> None:
        records = generate_records(1_000)
        self.assertEqual(len(records), 1_000)
        self.assertEqual(len({record["id"] for record in records}), 1_000)
        self.assertEqual(
            len({record["category"] for record in records[:976]}),
            10,
        )
        self.assertTrue(
            all(
                record["target_stages"] == ["pretrain"]
                for record in records[-4:]
            )
        )


if __name__ == "__main__":
    unittest.main()
