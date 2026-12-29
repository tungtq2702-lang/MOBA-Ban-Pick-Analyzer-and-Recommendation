import unittest

from recommendation import (
    _calculate_weighted_recommendation_score,
    get_recommendation_score_weights,
    normalize_relationship_score_with_evidence,
)


class RecommendationScoringTests(unittest.TestCase):
    def test_established_draft_weights_match_target(self):
        weights = get_recommendation_score_weights(3)

        self.assertEqual(
            weights,
            {
                "synergy": 0.275,
                "counter_response": 0.225,
                "lane_matchup": 0.15,
                "ban_pick_response": 0.05,
                "counterability": 0.05,
                "strength": 0.25,
            },
        )

    def test_early_draft_weights_apply_through_two_picks(self):
        expected = {
            "synergy": 0.275 * 0.35 / 0.75,
            "counter_response": 0.225 * 0.35 / 0.75,
            "lane_matchup": 0.15 * 0.35 / 0.75,
            "ban_pick_response": 0.05 * 0.35 / 0.75,
            "counterability": 0.05 * 0.35 / 0.75,
            "strength": 0.65,
        }

        for pick_count in (0, 2):
            actual = get_recommendation_score_weights(pick_count)
            for component, weight in expected.items():
                self.assertAlmostEqual(actual[component], weight)

    def test_weighted_scores_preserve_top_level_percentages(self):
        neutral_score = _calculate_weighted_recommendation_score(
            50, 50, 50, 50, 50, 50, 50, 3
        )
        established_strength_only = _calculate_weighted_recommendation_score(
            0, 0, 0, 0, 0, 0, 100, 3
        )
        established_fit_only = _calculate_weighted_recommendation_score(
            100, 100, 100, 100, 100, 100, 0, 3
        )
        early_strength_only = _calculate_weighted_recommendation_score(
            0, 0, 0, 0, 0, 0, 100, 2
        )
        early_fit_only = _calculate_weighted_recommendation_score(
            100, 100, 100, 100, 100, 100, 0, 2
        )

        self.assertEqual(neutral_score, 50)
        self.assertEqual(established_strength_only, 25)
        self.assertEqual(established_fit_only, 75)
        self.assertEqual(early_strength_only, 65)
        self.assertEqual(early_fit_only, 35)

    def test_sparse_low_sample_relationship_shrinks_toward_neutral(self):
        relationship_data = {
            (1, 2): {"wins": 0.0, "games": 0.5},
            (1, 3): {"wins": 1.0, "games": 2.0},
            (1, 4): {"wins": 2.0, "games": 3.0},
        }
        score = 0.5 / (0.5 + 5.0) * (0.35 * 0.5)

        adjusted_score = normalize_relationship_score_with_evidence(
            score,
            relationship_data,
            [(2, score)],
            candidate_hero_id=1,
            possible_pair_count=4,
        )

        self.assertAlmostEqual(adjusted_score, 48.8636, places=3)


if __name__ == "__main__":
    unittest.main()
