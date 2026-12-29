import unittest

import recommendation as recommendation_module

from recommendation import (
    _assign_hero_tiers,
    _calculate_weighted_recommendation_score,
    calculate_directional_relationship_difference,
    calculate_relationship_score,
    get_recommendation_score_weights,
    normalize_counter_relationship_score,
    normalize_relationship_score,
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

    def test_cached_relationship_ranks_match_strict_rank_semantics(self):
        relationship_data = {
            (1, 2): {"wins": 3.0, "games": 5.0},
            (1, 3): {"wins": 1.0, "games": 3.0},
            (1, 4): {"wins": 2.0, "games": 4.0},
        }
        directional_score = calculate_directional_relationship_difference(
            relationship_data,
            (1, 2),
        )
        directional_scores = [
            calculate_directional_relationship_difference(
                relationship_data,
                pair,
            )
            for pair in relationship_data
        ]
        relationship_score = calculate_relationship_score(
            relationship_data[(1, 2)]["wins"],
            relationship_data[(1, 2)]["games"],
        )
        relationship_scores = [
            calculate_relationship_score(stats["wins"], stats["games"])
            for stats in relationship_data.values()
        ]
        previous_analysis_data = recommendation_module._analysis_data
        recommendation_module._analysis_data = {
            "pick_pick_synergy": relationship_data,
            "draft_response_stats": relationship_data,
        }
        try:
            self.assertEqual(
                normalize_relationship_score(
                    relationship_score,
                    relationship_data,
                ),
                sum(value < relationship_score for value in relationship_scores)
                / (len(relationship_scores) - 1)
                * 100,
            )
            self.assertEqual(
                normalize_counter_relationship_score(
                    directional_score,
                    relationship_data,
                ),
                sum(
                    value < directional_score
                    for value in directional_scores
                )
                / (len(directional_scores) - 1)
                * 100,
            )
        finally:
            recommendation_module._analysis_data = previous_analysis_data

    def test_hero_tiers_follow_natural_score_breaks(self):
        scores = {
            1: 0,
            2: 1,
            3: 2,
            4: 10,
            5: 11,
            6: 12,
            7: 30,
            8: 31,
            9: 32,
            10: 100,
            11: 101,
            12: 102,
        }
        lanes = {hero_id: "DSL" for hero_id in scores}

        tiers = _assign_hero_tiers(scores, set(scores), lanes)

        self.assertEqual({tiers[hero_id] for hero_id in (1, 2, 3)}, {3})
        self.assertEqual({tiers[hero_id] for hero_id in (4, 5, 6)}, {2})
        self.assertEqual({tiers[hero_id] for hero_id in (7, 8, 9)}, {1})
        self.assertEqual({tiers[hero_id] for hero_id in (10, 11, 12)}, {0})

    def test_unanalysed_heroes_remain_tier_four(self):
        tiers = _assign_hero_tiers(
            {1: 20, 2: 40, 3: 40, 4: 60},
            {1, 2, 3},
            {1: "DSL", 2: "DSL", 3: "DSL", 4: "DSL"},
        )

        self.assertEqual(tiers[4], 4)
        self.assertEqual(tiers[1], 1)
        self.assertEqual(tiers[2], tiers[3])
        self.assertEqual(tiers[2], 0)

    def test_tiers_use_only_available_distinct_score_bands(self):
        tiers = _assign_hero_tiers(
            {1: 10, 2: 10, 3: 20},
            {1, 2, 3},
            {1: "DSL", 2: "DSL", 3: "DSL"},
        )

        self.assertEqual(tiers, {1: 1, 2: 1, 3: 0})


if __name__ == "__main__":
    unittest.main()
