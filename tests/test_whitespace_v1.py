import unittest

from innovation_graphrag.analysis.whitespace_v1 import (
    WhitespaceV1Input,
    score_whitespace_v1,
)


class TestWhitespaceV1(unittest.TestCase):
    def test_scores_expected_weighted_raw_value(self) -> None:
        result = score_whitespace_v1(
            WhitespaceV1Input(
                science_momentum=1.0,
                patent_crowding=0.0,
                translation_gap=1.0,
                feasibility=1.0,
                risk=0.0,
            )
        )
        self.assertAlmostEqual(result.raw_score, 0.7)
        self.assertAlmostEqual(result.normalized_score, 1.0)
        self.assertEqual(result.priority, "high")

    def test_lowest_signal_maps_to_low_priority(self) -> None:
        result = score_whitespace_v1(
            WhitespaceV1Input(
                science_momentum=0.0,
                patent_crowding=1.0,
                translation_gap=0.0,
                feasibility=0.0,
                risk=1.0,
            )
        )
        self.assertAlmostEqual(result.raw_score, -0.4)
        self.assertAlmostEqual(result.normalized_score, 0.0)
        self.assertEqual(result.priority, "low")

    def test_balanced_signals_land_in_medium_band(self) -> None:
        result = score_whitespace_v1(
            WhitespaceV1Input(
                science_momentum=0.5,
                patent_crowding=0.5,
                translation_gap=0.5,
                feasibility=0.5,
                risk=0.5,
            )
        )
        self.assertAlmostEqual(result.raw_score, 0.15)
        self.assertAlmostEqual(result.normalized_score, 0.5)
        self.assertEqual(result.priority, "medium")

    def test_rejects_out_of_range_values(self) -> None:
        with self.assertRaises(ValueError):
            score_whitespace_v1(
                WhitespaceV1Input(
                    science_momentum=1.1,
                    patent_crowding=0.0,
                    translation_gap=0.0,
                    feasibility=0.0,
                    risk=0.0,
                )
            )

    def test_rejects_non_finite_values(self) -> None:
        with self.assertRaises(ValueError):
            score_whitespace_v1(
                WhitespaceV1Input(
                    science_momentum=float("nan"),
                    patent_crowding=0.0,
                    translation_gap=0.0,
                    feasibility=0.0,
                    risk=0.0,
                )
            )


if __name__ == "__main__":
    unittest.main()
