import unittest

from innovation_graphrag.analysis.whitespace_v1 import WhitespaceV1Input, score_whitespace_v1


class TestWhitespaceV1Edges(unittest.TestCase):
    def test_medium_threshold_inclusive(self) -> None:
        result = score_whitespace_v1(
            WhitespaceV1Input(
                science_momentum=0.0,
                patent_crowding=0.10,
                translation_gap=0.0,
                feasibility=0.0,
                risk=0.0,
            )
        )
        self.assertGreaterEqual(result.normalized_score, 0.34)
        self.assertEqual(result.priority, "medium")

    def test_below_medium_threshold_is_low(self) -> None:
        result = score_whitespace_v1(
            WhitespaceV1Input(
                science_momentum=0.0,
                patent_crowding=0.11,
                translation_gap=0.0,
                feasibility=0.0,
                risk=0.0,
            )
        )
        self.assertLess(result.normalized_score, 0.34)
        self.assertEqual(result.priority, "low")

    def test_high_threshold_inclusive(self) -> None:
        result = score_whitespace_v1(
            WhitespaceV1Input(
                science_momentum=1.0,
                patent_crowding=0.0,
                translation_gap=0.2,
                feasibility=0.0,
                risk=0.0,
            )
        )
        self.assertGreaterEqual(result.normalized_score, 0.67)
        self.assertEqual(result.priority, "high")

    def test_below_high_threshold_is_medium(self) -> None:
        result = score_whitespace_v1(
            WhitespaceV1Input(
                science_momentum=1.0,
                patent_crowding=0.0,
                translation_gap=0.18,
                feasibility=0.0,
                risk=0.0,
            )
        )
        self.assertLess(result.normalized_score, 0.67)
        self.assertEqual(result.priority, "medium")

    def test_rejects_infinite_values(self) -> None:
        with self.assertRaises(ValueError):
            score_whitespace_v1(
                WhitespaceV1Input(
                    science_momentum=float("inf"),
                    patent_crowding=0.0,
                    translation_gap=0.0,
                    feasibility=0.0,
                    risk=0.0,
                )
            )


if __name__ == "__main__":
    unittest.main()
