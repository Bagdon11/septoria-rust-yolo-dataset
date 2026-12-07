import unittest

from scripts.build_dataset import CLASS_NAMES, SPLITS, group_bucket, select_split


class SplitTests(unittest.TestCase):
    def test_fixed_class_ids_are_stable(self) -> None:
        self.assertEqual(
            CLASS_NAMES,
            ("septoria", "stripe_rust", "leaf_rust", "black_rust"),
        )

    def test_same_group_always_receives_same_split(self) -> None:
        first = select_split("plant-17", "test-seed", 0.70, 0.15)
        for _ in range(10):
            self.assertEqual(
                first, select_split("plant-17", "test-seed", 0.70, 0.15)
            )
        self.assertIn(first, SPLITS)

    def test_bucket_is_between_zero_and_one(self) -> None:
        for group_id in ("a", "b", "plant-17", "session-3"):
            self.assertGreaterEqual(group_bucket(group_id, "test-seed"), 0.0)
            self.assertLess(group_bucket(group_id, "test-seed"), 1.0)


if __name__ == "__main__":
    unittest.main()

