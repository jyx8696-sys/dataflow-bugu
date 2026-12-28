from __future__ import annotations

import unittest

from tools.generate_synthetic_seeds import (
    MAX_RANDOM_TARGET_RECORDS,
    MIN_RANDOM_TARGET_RECORDS,
    generate_records,
    plan_record_counts,
)


class SyntheticGeneratorTests(unittest.TestCase):
    def test_standard_plan(self) -> None:
        plan = plan_record_counts()
        target = plan["target_records"]
        self.assertGreaterEqual(target, MIN_RANDOM_TARGET_RECORDS)
        self.assertLessEqual(target, MAX_RANDOM_TARGET_RECORDS)
        self.assertEqual(
            plan["base_records"]
            + plan["exact_duplicates"]
            + plan["near_duplicates"]
            + plan["short_records"],
            target,
        )
        self.assertGreaterEqual(
            plan["exact_duplicates"] / target,
            0.0075,
        )
        self.assertLessEqual(
            plan["exact_duplicates"] / target,
            0.0125,
        )

    def test_generate_records_with_unique_ids(self) -> None:
        plan = plan_record_counts(1_000, seed=7)
        records = generate_records(1_000, seed=7)
        self.assertEqual(len(records), 1_000)
        self.assertEqual(len({record["id"] for record in records}), 1_000)
        self.assertEqual(
            len(
                {
                    record["category"]
                    for record in records[: plan["base_records"]]
                }
            ),
            10,
        )
        self.assertTrue(
            all(
                record["target_stages"] == ["pretrain"]
                for record in records[-plan["short_records"] :]
            )
        )

    def test_seed_is_reproducible_and_changes_context(self) -> None:
        first = generate_records(200, seed=11)
        reproduced = generate_records(200, seed=11)
        different = generate_records(200, seed=12)
        self.assertEqual(first, reproduced)
        self.assertNotEqual(first[0]["content"], different[0]["content"])


if __name__ == "__main__":
    unittest.main()
