from bisect import bisect_left


_analysis_data = None
_normalized_relationship_score_cache = {}
SAMPLE_CONFIDENCE_PRIOR_GAMES = 5.0
COUNTERABILITY_PENALTY_WEIGHT = 0.2
MAX_COUNTERABILITY_PENALTY = 100 * COUNTERABILITY_PENALTY_WEIGHT
EARLY_DRAFT_PICK_LIMIT = 2
EARLY_DRAFT_FIT_WEIGHT = 0.35
EARLY_STRENGTH_WEIGHT = 0.65
ESTABLISHED_SCORE_WEIGHTS = {
    "synergy": 0.275,
    "counter_response": 0.225,
    "lane_matchup": 0.15,
    "ban_pick_response": 0.05,
    "counterability": 0.05,
    "strength": 0.25,
}


def get_recommendation_score_weights(total_picks):
    if total_picks > EARLY_DRAFT_PICK_LIMIT:
        return ESTABLISHED_SCORE_WEIGHTS.copy()

    relationship_scale = EARLY_DRAFT_FIT_WEIGHT / (
        1 - ESTABLISHED_SCORE_WEIGHTS["strength"]
    )
    weights = {
        component: weight * relationship_scale
        for component, weight in ESTABLISHED_SCORE_WEIGHTS.items()
        if component != "strength"
    }
    weights["strength"] = EARLY_STRENGTH_WEIGHT
    return weights


def _assign_hero_tiers(hero_strength_scores, appeared_hero_ids, hero_lanes):
    if not hero_strength_scores:
        return {}

    hero_tiers = {
        hero_id: 4
        for hero_id in hero_strength_scores
        if hero_id not in appeared_hero_ids
    }
    heroes_by_lane = {}
    for hero_id, score in hero_strength_scores.items():
        if hero_id in appeared_hero_ids:
            lane = hero_lanes.get(hero_id)
            heroes_by_lane.setdefault(lane, []).append((hero_id, score))

    for lane_heroes in heroes_by_lane.values():
        scores_by_frequency = {}
        for _, score in lane_heroes:
            scores_by_frequency[score] = scores_by_frequency.get(score, 0) + 1
        unique_scores = sorted(scores_by_frequency)
        tier_count = min(4, len(unique_scores))

        prefix_counts = [0]
        prefix_sums = [0]
        prefix_squared_sums = [0]
        for score in unique_scores:
            count = scores_by_frequency[score]
            prefix_counts.append(prefix_counts[-1] + count)
            prefix_sums.append(prefix_sums[-1] + score * count)
            prefix_squared_sums.append(
                prefix_squared_sums[-1] + score * score * count
            )

        def interval_sse(start, end):
            count = prefix_counts[end] - prefix_counts[start]
            score_sum = prefix_sums[end] - prefix_sums[start]
            squared_sum = (
                prefix_squared_sums[end] - prefix_squared_sums[start]
            )
            return squared_sum - score_sum * score_sum / count

        score_count = len(unique_scores)
        costs = [
            [float("inf")] * (score_count + 1)
            for _ in range(tier_count + 1)
        ]
        split_points = [
            [None] * (score_count + 1)
            for _ in range(tier_count + 1)
        ]
        costs[0][0] = 0

        # Minimize within-tier squared error while keeping equal scores together.
        for tiers in range(1, tier_count + 1):
            for end in range(tiers, score_count + 1):
                for start in range(tiers - 1, end):
                    cost = costs[tiers - 1][start] + interval_sse(
                        start,
                        end,
                    )
                    if cost < costs[tiers][end]:
                        costs[tiers][end] = cost
                        split_points[tiers][end] = start

        score_tiers = {}
        end = score_count
        for tier in range(tier_count, 0, -1):
            start = split_points[tier][end]
            display_tier = tier_count - tier
            for score in unique_scores[start:end]:
                score_tiers[score] = display_tier
            end = start

        for hero_id, score in lane_heroes:
            hero_tiers[hero_id] = score_tiers[score]

    return hero_tiers


def _adjust_positive_strength_for_pick_confidence(strength_score, pick_count):
    if strength_score <= 50:
        return strength_score

    pick_confidence = pick_count / (
        pick_count + SAMPLE_CONFIDENCE_PRIOR_GAMES
    )
    return 50 + (strength_score - 50) * pick_confidence


def _get_analysis_data():
    global _analysis_data

    if _analysis_data is None:
        from analysis import build_analysis_data

        _analysis_data = build_analysis_data()
        hero_stats = _analysis_data["hero_stats"]
        rates = [(hero[5], hero[6], hero[7]) for hero in hero_stats]

        if rates:
            min_pick_rate = min(rate[0] for rate in rates)
            max_pick_rate = max(rate[0] for rate in rates)
            min_ban_rate = min(rate[1] for rate in rates)
            max_ban_rate = max(rate[1] for rate in rates)
            min_win_rate = min(rate[2] for rate in rates)
            max_win_rate = max(rate[2] for rate in rates)
        else:
            min_pick_rate = max_pick_rate = 0
            min_ban_rate = max_ban_rate = 0
            min_win_rate = max_win_rate = 0

        hero_strength_scores = {}
        for (
            hero_id,
            _,
            pick_count,
            _,
            _,
            pick_rate,
            ban_rate,
            win_rate,
        ) in hero_stats:
            normalized_pick_rate = (
                (pick_rate - min_pick_rate) / (max_pick_rate - min_pick_rate) * 100
                if max_pick_rate != min_pick_rate
                else 0
            )
            normalized_ban_rate = (
                (ban_rate - min_ban_rate) / (max_ban_rate - min_ban_rate) * 100
                if max_ban_rate != min_ban_rate
                else 0
            )
            normalized_win_rate = (
                (win_rate - min_win_rate) / (max_win_rate - min_win_rate) * 100
                if max_win_rate != min_win_rate
                else 0
            )
            win_rate_confidence = pick_count / (
                pick_count + SAMPLE_CONFIDENCE_PRIOR_GAMES
            )
            reliable_win_rate_score = 50 + (
                normalized_win_rate - 50
            ) * win_rate_confidence
            strength_score = (
                normalized_ban_rate * 0.5
                + normalized_pick_rate * 0.3
                + reliable_win_rate_score * 0.2
            )
            hero_strength_scores[hero_id] = (
                _adjust_positive_strength_for_pick_confidence(
                    strength_score,
                    pick_count,
                )
            )

        _analysis_data["hero_names"] = {
            hero_id: hero_name
            for hero_id, hero_name, *_ in hero_stats
        }
        _analysis_data["hero_strength_scores"] = hero_strength_scores
        appeared_hero_ids = {
            hero_id
            for hero_id, _, pick_count, ban_count, *_ in hero_stats
            if pick_count > 0 or ban_count > 0
        }
        _analysis_data["hero_tiers"] = _assign_hero_tiers(
            hero_strength_scores,
            appeared_hero_ids,
            _analysis_data["hero_lanes"],
        )

    return _analysis_data

TOURNAMENT_ORDER = [
    ("Blue", "Ban"),
    ("Red", "Ban"),
    ("Blue", "Ban"),
    ("Red", "Ban"),

    ("Blue", "Pick"),
    ("Red", "Pick"),
    ("Red", "Pick"),
    ("Blue", "Pick"),
    ("Blue", "Pick"),
    ("Red", "Pick"),

    ("Red", "Ban"),
    ("Blue", "Ban"),
    ("Red", "Ban"),
    ("Blue", "Ban"),

    ("Red", "Pick"),
    ("Blue", "Pick"),
    ("Blue", "Pick"),
    ("Red", "Pick")
]

RANKING_ORDER = [
    ("Blue", "Ban"),
    ("Blue", "Ban"),
    ("Blue", "Ban"),
    ("Blue", "Ban"),
    ("Blue", "Ban"),

    ("Red", "Ban"),
    ("Red", "Ban"),
    ("Red", "Ban"),
    ("Red", "Ban"),
    ("Red", "Ban"),

    ("Blue", "Pick"),

    ("Red", "Pick"),
    ("Red", "Pick"),

    ("Blue", "Pick"),
    ("Blue", "Pick"),

    ("Red", "Pick"),
    ("Red", "Pick"),

    ("Blue", "Pick"),
    ("Blue", "Pick"),

    ("Red", "Pick")
]

def get_hero_name(hero_id):
    return _get_analysis_data()["hero_names"].get(hero_id)

def get_hero_lane(hero_id):
    return _get_analysis_data()["hero_lanes"].get(hero_id)

def get_draft_position(mode, current_draft):
    if mode == "Tournament":
        return TOURNAMENT_ORDER[len(current_draft)]
    
    return RANKING_ORDER[len(current_draft)]

def get_available_heroes(drafted_hero_ids, lane):
    drafted_hero_ids = set(drafted_hero_ids)
    data = _get_analysis_data()
    return [
        (hero_id, hero_name)
        for hero_id, hero_name, *_ in data["hero_stats"]
        if data["hero_lanes"].get(hero_id) == lane
        and hero_id not in drafted_hero_ids
    ]

def calculate_hero_strength_score(hero_id):
    return _get_analysis_data()["hero_strength_scores"].get(hero_id, 0)


def get_hero_tier(hero_id):
    return _get_analysis_data()["hero_tiers"].get(hero_id)


LOW_SAMPLE_MIN_GAMES = 5.0
LOW_SAMPLE_MAX_GAMES = 7.0
LOW_SAMPLE_MIN_CONFIDENCE = 0.5


def calculate_relationship_score(wins, games):
    win_rate = wins / games * 100
    raw_score = wins * 0.25 + win_rate * 0.4 + games * 0.35
    confidence = games / (games + SAMPLE_CONFIDENCE_PRIOR_GAMES)

    sample_band_confidence = max(
        0,
        min(
            1,
            games - LOW_SAMPLE_MIN_GAMES + 1,
            LOW_SAMPLE_MAX_GAMES + 1 - games,
        ),
    )
    if sample_band_confidence:
        above_threshold = max(0, min(1, (win_rate - 50) / 50))
        win_rate_confidence = (
            LOW_SAMPLE_MIN_CONFIDENCE
            + (1 - LOW_SAMPLE_MIN_CONFIDENCE) * above_threshold
        )
        confidence *= 1 - sample_band_confidence * (1 - win_rate_confidence)

    return raw_score * confidence

def calculate_directional_relationship_difference(relationship_data, pair):
    forward = relationship_data.get(pair)
    reverse = relationship_data.get((pair[1], pair[0]))

    forward_score = (
        calculate_relationship_score(forward["wins"], forward["games"])
        if forward is not None
        else 0
    )
    reverse_score = (
        calculate_relationship_score(reverse["wins"], reverse["games"])
        if reverse is not None
        else 0
    )

    return forward_score - reverse_score


def _get_normalized_relationship_scores(relationship_data, directional=False):
    cache_key = None
    if _analysis_data is not None:
        relationship_keys = (
            "pick_pick_synergy",
            "ban_pick_synergy",
            "draft_response_stats",
            "ban_pick_response_stats",
        )
        if any(
            relationship_data is _analysis_data.get(key)
            for key in relationship_keys
        ):
            cache_key = (id(relationship_data), directional)
            cached = _normalized_relationship_score_cache.get(cache_key)
            if cached is not None and cached[0] is relationship_data:
                return cached[1]

    if directional:
        scores = [
            calculate_directional_relationship_difference(
                relationship_data,
                pair,
            )
            for pair in relationship_data
        ]
    else:
        scores = [
            calculate_relationship_score(data["wins"], data["games"])
            for data in relationship_data.values()
        ]

    sorted_scores = tuple(sorted(scores))
    if cache_key is not None:
        _normalized_relationship_score_cache[cache_key] = (
            relationship_data,
            sorted_scores,
        )
    return sorted_scores


def get_relationship_score_range (relationship_data):
    scores = []
    
    for pair, data in relationship_data.items():
        wins = data["wins"]
        games = data["games"]
        
        score = calculate_relationship_score(wins, games)
        
        scores.append(score)
        
        if not scores:
            return 0, 0
        
        return min(scores), max(scores)
    
def normalize_relationship_score(score, relationship_data):
    all_scores = _get_normalized_relationship_scores(relationship_data)
    
    if not all_scores:
        return 50
    
    if len(all_scores) == 1:
        return 50

    return (bisect_left(all_scores, score) / (len(all_scores) - 1)) * 100

def normalize_counter_relationship_score(score, relationship_data):
    directional_scores = _get_normalized_relationship_scores(
        relationship_data,
        directional=True,
    )

    if not directional_scores:
        return 50

    if len(directional_scores) == 1:
        return 50

    return (
        bisect_left(directional_scores, score)
        / (len(directional_scores) - 1)
        * 100
    )


def normalize_relationship_score_with_evidence(
    score,
    relationship_data,
    details,
    candidate_hero_id,
    possible_pair_count,
    directional=False,
):
    if not details or not possible_pair_count:
        return 50

    if directional:
        normalized_score = normalize_counter_relationship_score(
            score,
            relationship_data,
        )
    else:
        normalized_score = normalize_relationship_score(
            score,
            relationship_data,
        )

    pair_confidences = []
    for other_hero_id, _ in details:
        if directional:
            pair_stats = (
                relationship_data.get((candidate_hero_id, other_hero_id)),
                relationship_data.get((other_hero_id, candidate_hero_id)),
            )
        else:
            pair_stats = (
                relationship_data.get(
                    tuple(sorted((candidate_hero_id, other_hero_id)))
                ),
            )

        games = sum(
            stats["games"]
            for stats in pair_stats
            if stats is not None
        )
        pair_confidences.append(
            games / (games + SAMPLE_CONFIDENCE_PRIOR_GAMES)
            if games
            else 0
        )

    coverage = min(len(details) / possible_pair_count, 1)
    sample_confidence = sum(pair_confidences) / len(pair_confidences)
    evidence_confidence = coverage * sample_confidence
    return 50 + (normalized_score - 50) * evidence_confidence


def _calculate_weighted_recommendation_score(
    direct_synergy,
    indirect_synergy,
    counter_response,
    lane_matchup,
    ban_pick_response,
    counterability,
    strength,
    total_picks,
):
    weights = get_recommendation_score_weights(total_picks)
    synergy_score = (2 * direct_synergy + indirect_synergy) / 3
    return (
        weights["synergy"] * synergy_score
        + weights["counter_response"] * counter_response
        + weights["lane_matchup"] * lane_matchup
        + weights["ban_pick_response"] * ban_pick_response
        + weights["counterability"] * counterability
        + weights["strength"] * strength
    )


def get_synergy_reason(candidate_name, other_name, score):

    if score >= 90:
        strength = "exceptional"

    elif score >= 80:
        strength = "strong"

    elif score >= 70:
        strength = "good"

    elif score >= 60:
        strength = "solid"

    elif score >= 50:
        strength = "decent"

    else:
        return None

    return (
        f"Based on recent pro drafts, {candidate_name} has {strength} synergy with "
        f"{other_name}."
    )

def get_ban_pick_synergy_reason(candidate_name, other_name, score):

    if score >= 90:
        strength = "almost always"

    elif score >= 80:
        strength = "very frequently"

    elif score >= 70:
        strength = "frequently"

    elif score >= 60:
        strength = "fairly often"

    elif score >= 50:
        strength = "occasionally"

    else:
        return None

    return (
        f"Based on recent pro drafts, opponents {strength} banned {candidate_name} when "
        f"{other_name} was picked."
    )

def get_counter_reason(candidate_name, other_name, score):

    if score >= 90:
        strength = "excellent"

    elif score >= 80:
        strength = "strong"

    elif score >= 70:
        strength = "favorable"

    elif score >= 60:
        strength = "decent"

    elif score >= 50:
        strength = "playable"

    else:
        return None

    return (
        f"Based on recent pro drafts, {candidate_name} has a {strength} matchup into "
        f"{other_name}."
    )

def get_ban_pick_counter_reason(candidate_name, other_name, score):

    if score >= 90:
        strength = "would have had a nightmare matchup"

    elif score >= 80:
        strength = "would have faced a tough matchup"

    elif score >= 70:
        strength = "would have had a rough matchup"

    elif score >= 60:
        strength = "would have had a harder"

    elif score >= 50:
        strength = "would have faced some extra pressure"

    else:
        return None

    return (
        f"Based on recent pro drafts, without {candidate_name} being banned, {other_name} "
        f"{strength}."
    )

def calculate_direct_synergy_score(candidate_hero_id, ally_picks):
    pick_pick_synergy = _get_analysis_data()["pick_pick_synergy"]
    total_score = 0
    pair_count = 0
    details = []
    
    for ally_hero_id in ally_picks:
        pair = tuple(sorted((candidate_hero_id, ally_hero_id)))
        
        if pair in pick_pick_synergy:
            games = pick_pick_synergy[pair]["games"]
            wins = pick_pick_synergy[pair]["wins"]
            
            relationship_score = calculate_relationship_score(wins, games)
            
            total_score += relationship_score
            pair_count += 1
            
            details.append((ally_hero_id, relationship_score))
        
    if pair_count == 0:
        return 0, []
            
    return total_score / pair_count, details

def calculate_indirect_synergy_score(candidate_hero_id, ally_picks):
    ban_pick_synergy = _get_analysis_data()["ban_pick_synergy"]
    total_score = 0
    pair_count = 0
    details = []
    
    for ally_hero_id in ally_picks:
        pair = tuple(sorted((candidate_hero_id, ally_hero_id)))
        
        if pair in ban_pick_synergy:
            games = ban_pick_synergy[pair]["games"]
            wins = ban_pick_synergy[pair]["wins"]
            
            relationship_score = calculate_relationship_score(wins, games)
            
            total_score += relationship_score
            pair_count += 1
            
            details.append((ally_hero_id, relationship_score))
             
    if pair_count == 0:
        return 0, []
    
    return total_score / pair_count, details

def calculate_response_score(candidate_hero_id, enemy_picks):
    draft_response_stats = _get_analysis_data()["draft_response_stats"]
    total_score = 0
    pair_count = 0
    details = []
    
    for enemy_hero_id in enemy_picks:
        pair = (candidate_hero_id, enemy_hero_id)
        reverse_pair = (enemy_hero_id, candidate_hero_id)

        if pair in draft_response_stats or reverse_pair in draft_response_stats:
            relationship_difference = calculate_directional_relationship_difference(
                draft_response_stats, pair
            )
            total_score += relationship_difference
            pair_count += 1
            details.append((enemy_hero_id, relationship_difference))
            
    if pair_count == 0:
        return 0, []
    
    return total_score / pair_count, details

def calculate_ban_pick_response_score(candidate_hero_id, enemy_picks):
    ban_pick_response_stats = _get_analysis_data()["ban_pick_response_stats"]
    total_score = 0
    pair_count = 0
    details = []
    
    for enemy_hero_id in enemy_picks:
        pair = (candidate_hero_id, enemy_hero_id)
        reverse_pair = (enemy_hero_id, candidate_hero_id)

        if pair in ban_pick_response_stats or reverse_pair in ban_pick_response_stats:
            relationship_difference = calculate_directional_relationship_difference(
                ban_pick_response_stats, pair
            )
            total_score += relationship_difference
            pair_count += 1
            details.append((enemy_hero_id, relationship_difference))
        
    if pair_count == 0:
        return 0, []
    
    return total_score / pair_count, details   
    

def calculate_lane_matchup_score(candidate_hero_id, enemy_picks):
    lane_matchup_stats = _get_analysis_data()["lane_matchup_stats"]
    matchup_scores = []
    details = []

    for enemy_hero_id in enemy_picks:
        stats = lane_matchup_stats.get((candidate_hero_id, enemy_hero_id))
        if stats is None:
            continue

        games = stats["games"]
        win_rate = stats["wins"] / games * 100
        confidence = games / (games + SAMPLE_CONFIDENCE_PRIOR_GAMES)
        reliable_win_rate = 50 + (win_rate - 50) * confidence
        matchup_scores.append(reliable_win_rate)
        details.append((enemy_hero_id, reliable_win_rate, games))

    if not matchup_scores:
        return 50, []

    return sum(matchup_scores) / len(matchup_scores), details


def calculate_counterability_penalty(candidate_hero_id, mode, current_draft):
    analysis_data = _get_analysis_data()
    draft_order = TOURNAMENT_ORDER if mode == "Tournament" else RANKING_ORDER
    candidate_index = len(current_draft)
    if candidate_index >= len(draft_order):
        return 0

    candidate_side, action = draft_order[candidate_index]
    if action != "Pick":
        return 0

    future_enemy_picks = sum(
        side != candidate_side and future_action == "Pick"
        for side, future_action in draft_order[candidate_index + 1:]
    )
    if not future_enemy_picks:
        return 0

    counterability_stats = analysis_data["draft_counterability_stats"]
    baselines = analysis_data["draft_counterability_baselines"]
    candidate_order = candidate_index + 1
    candidate_stats = counterability_stats.get(
        (candidate_order, candidate_hero_id)
    )

    if candidate_stats is not None:
        orders_to_score = (candidate_order,)
    elif mode == "Tournament" and candidate_order in baselines:
        return None
    else:
        orders_to_score = tuple(
            observed_order
            for observed_order, hero_id in counterability_stats
            if hero_id == candidate_hero_id
        )

    weighted_excess = 0
    total_games = 0
    for observed_order in orders_to_score:
        stats = counterability_stats.get((observed_order, candidate_hero_id))
        baseline = baselines.get(observed_order)
        if stats is None or baseline is None or not stats["games"]:
            continue

        baseline_win_rate = baseline["wins"] / baseline["games"]
        hero_win_rate = stats["wins"] / stats["games"]
        confidence = stats["games"] / (
            stats["games"] + SAMPLE_CONFIDENCE_PRIOR_GAMES
        )
        excess_response_win_rate = (
            hero_win_rate - baseline_win_rate
        ) * confidence
        weighted_excess += excess_response_win_rate * stats["games"]
        total_games += stats["games"]

    if not total_games:
        return None

    relative_vulnerability = max(0, weighted_excess / total_games)
    opportunity_ratio = min(future_enemy_picks / 5, 1)
    return (
        relative_vulnerability
        * 100
        * COUNTERABILITY_PENALTY_WEIGHT
        * opportunity_ratio
    )


def generate_hero_scores(mode, current_draft, ally_picks, enemy_picks, drafted_hero_ids, lane):
    available_heroes = get_available_heroes(drafted_hero_ids, lane)
    analysis_data = _get_analysis_data()
    hero_scores = []
    
    for hero_id, hero_name in available_heroes:
        strength_score = calculate_hero_strength_score(hero_id)
        direct_score, direct_details = (calculate_direct_synergy_score(hero_id, ally_picks))
        indirect_score, indirect_details = (calculate_indirect_synergy_score(hero_id, ally_picks))
        response_score, response_details = (calculate_response_score(hero_id, enemy_picks))
        ban_pick_response_score, ban_pick_response_details = (calculate_ban_pick_response_score(hero_id, enemy_picks))
        lane_matchup_score, lane_matchup_details = calculate_lane_matchup_score(
            hero_id,
            enemy_picks,
        )
        counterability_penalty = calculate_counterability_penalty(
            hero_id,
            mode,
            current_draft,
        )

        direct_synergy = normalize_relationship_score_with_evidence(
            direct_score,
            analysis_data["pick_pick_synergy"],
            direct_details,
            hero_id,
            len(ally_picks),
        )
        indirect_synergy = normalize_relationship_score_with_evidence(
            indirect_score,
            analysis_data["ban_pick_synergy"],
            indirect_details,
            hero_id,
            len(ally_picks),
        )
        counter_response = normalize_relationship_score_with_evidence(
            response_score,
            analysis_data["draft_response_stats"],
            response_details,
            hero_id,
            len(enemy_picks),
            directional=True,
        )
        ban_pick_response = normalize_relationship_score_with_evidence(
            ban_pick_response_score,
            analysis_data["ban_pick_response_stats"],
            ban_pick_response_details,
            hero_id,
            len(enemy_picks),
            directional=True,
        )
        counterability_score = (
            50
            if counterability_penalty is None
            else max(
                0,
                100
                - counterability_penalty
                * 100
                / MAX_COUNTERABILITY_PENALTY,
            )
        )
        final_score = _calculate_weighted_recommendation_score(
            direct_synergy,
            indirect_synergy,
            counter_response,
            lane_matchup_score,
            ban_pick_response,
            counterability_score,
            strength_score,
            len(ally_picks) + len(enemy_picks),
        )
        
        hero_scores.append(
            (
                hero_id, 
                hero_name, 
                round(final_score, 2), 
                round(direct_score, 2), 
                round(indirect_score, 2), 
                round(response_score, 2), 
                round(ban_pick_response_score, 2), 
                round(strength_score, 2), 
                direct_details, 
                indirect_details, 
                response_details, 
                ban_pick_response_details,
                lane_matchup_details,
                (
                    round(counterability_penalty, 2)
                    if counterability_penalty is not None
                    else None
                ),
            )
        )
        
    return hero_scores

def recommend_heroes(mode, current_draft, ally_picks, enemy_picks, drafted_hero_ids, lane):
    hero_scores = generate_hero_scores(mode, current_draft, ally_picks, enemy_picks, drafted_hero_ids, lane)
    hero_scores.sort(key=lambda x: x[2], reverse=True)
    return hero_scores[:6]

def _get_missing_lanes(picks, hero_lanes, excluded_lanes=()):
    picked_lanes = {
        hero_lanes[hero_id]
        for hero_id in picks
        if hero_id in hero_lanes and hero_lanes[hero_id]
    }
    return [
        lane
        for lane in ("DSL", "JUG", "MID", "ADL", "SUP")
        if lane not in picked_lanes and lane not in excluded_lanes
    ]


def _recommend_next_team_pick(
    mode,
    current_draft,
    ally_picks,
    enemy_picks,
    drafted_hero_ids,
    lanes,
):
    best_recommendation = None

    for lane in lanes:
        recommendations = recommend_heroes(
            mode,
            current_draft,
            ally_picks,
            enemy_picks,
            drafted_hero_ids,
            lane,
        )
        if recommendations and (
            best_recommendation is None
            or recommendations[0][2] > best_recommendation[2]
        ):
            best_recommendation = recommendations[0]

    return best_recommendation


def predict_future_draft(
    mode,
    current_draft,
    ally_picks,
    enemy_picks,
    drafted_hero_ids,
    my_lane,
    cursor,
    my_side="Blue",
    hypothetical_ally_pick=None,
):
    draft_order = TOURNAMENT_ORDER if mode == "Tournament" else RANKING_ORDER
    if len(current_draft) >= len(draft_order):
        return [], []

    hero_lanes = _get_analysis_data()["hero_lanes"]
    predicted_ally_picks = []
    predicted_enemy_picks = []
    simulated_ally_picks = ally_picks.copy()
    simulated_enemy_picks = enemy_picks.copy()
    simulated_drafted_ids = set(drafted_hero_ids)
    ally_missing_lanes = _get_missing_lanes(ally_picks, hero_lanes)
    ally_future_pick_count = sum(
        side == my_side and action == "Pick"
        for side, action in draft_order[len(current_draft):]
    )
    reserve_ally_pick = (
        my_lane in ally_missing_lanes and ally_future_pick_count > 0
    )
    if (
        hypothetical_ally_pick is not None
        and my_lane in ally_missing_lanes
        and ally_future_pick_count == 0
    ):
        simulated_ally_picks.append(hypothetical_ally_pick)
        simulated_drafted_ids.add(hypothetical_ally_pick)

    for index in range(len(current_draft), len(draft_order)):
        side, action = draft_order[index]
        if action != "Pick":
            continue

        if side == my_side:
            if reserve_ally_pick:
                if hypothetical_ally_pick is not None:
                    simulated_ally_picks.append(hypothetical_ally_pick)
                    simulated_drafted_ids.add(hypothetical_ally_pick)
                reserve_ally_pick = False
                continue

            available_lanes = _get_missing_lanes(
                simulated_ally_picks,
                hero_lanes,
                excluded_lanes=(my_lane,),
            )
            recommendation = _recommend_next_team_pick(
                mode,
                current_draft[:index],
                simulated_ally_picks,
                simulated_enemy_picks,
                simulated_drafted_ids,
                available_lanes,
            )
            if recommendation is not None:
                hero_id = recommendation[0]
                predicted_ally_picks.append(hero_id)
                simulated_ally_picks.append(hero_id)
                simulated_drafted_ids.add(hero_id)
        else:
            available_lanes = _get_missing_lanes(
                simulated_enemy_picks,
                hero_lanes,
            )
            recommendation = _recommend_next_team_pick(
                mode,
                current_draft[:index],
                simulated_enemy_picks,
                simulated_ally_picks,
                simulated_drafted_ids,
                available_lanes,
            )
            if recommendation is not None:
                hero_id = recommendation[0]
                predicted_enemy_picks.append(hero_id)
                simulated_enemy_picks.append(hero_id)
                simulated_drafted_ids.add(hero_id)

    return predicted_ally_picks, predicted_enemy_picks

SLOT_SCORE_WEIGHTS = {
    1: (0.70, 0.30),
    2: (0.75, 0.25),
    3: (0.80, 0.20),
    4: (0.85, 0.15),
    5: (0.90, 0.10),
}


def get_draft_score_weights(slot):
    slot = max(1, min(5, slot))
    return SLOT_SCORE_WEIGHTS[slot]

def recommend_heroes_with_prediction(
    mode,
    current_draft,
    ally_picks,
    enemy_picks,
    drafted_hero_ids,
    lane,
    cursor,
    my_side="Blue",
):
    current_scores = generate_hero_scores(mode, current_draft, ally_picks, enemy_picks, drafted_hero_ids, lane)
    current_weight, future_weight = get_draft_score_weights(len(ally_picks) + 1)

    final_scores = []
    for current_data in current_scores:
        hero_id, hero_name, current_score = current_data[:3]
        predicted_ally_picks, predicted_enemy_picks = predict_future_draft(
            mode,
            current_draft,
            ally_picks,
            enemy_picks,
            drafted_hero_ids,
            lane,
            cursor,
            my_side,
            hypothetical_ally_pick=hero_id,
        )
        future_drafted_ids = set(drafted_hero_ids)
        future_drafted_ids.update(predicted_ally_picks)
        future_drafted_ids.update(predicted_enemy_picks)
        future_scores = generate_hero_scores(
            mode,
            current_draft,
            ally_picks + predicted_ally_picks,
            enemy_picks + predicted_enemy_picks,
            future_drafted_ids,
            lane,
        )
        future_data = next(
            (data for data in future_scores if data[0] == hero_id),
            None,
        )
        future_score = future_data[2] if future_data is not None else 0
        final_score = (
            current_score * current_weight
            + future_score * future_weight
        )

        final_scores.append(
            (
                hero_id, 
                hero_name,
                round(final_score, 2),
                round(current_score, 2),
                round(future_score, 2),
                current_data,
                future_data,
            )
        )
        
    final_scores.sort(key=lambda x: x[2], reverse=True)
        
    return final_scores

def get_recommendation_reasons(candidate_name, current_data, future_data):
    evidence = []
    
    if current_data is None:
        return evidence
    
    direct_details = current_data[8]
    indirect_details = current_data[9]
    response_details = current_data[10]
    ban_pick_response_details = current_data[11]
    analysis_data = _get_analysis_data()
    
    # Pick-Pick Synergy
    for hero_id, score in direct_details:
        other_name = get_hero_name(hero_id)
        
        if other_name is None:
            continue
        
        normalized_score = normalize_relationship_score(
            score, analysis_data["pick_pick_synergy"]
        )
        
        reason = get_synergy_reason(candidate_name, other_name, normalized_score)
        
        if reason is not None:
            evidence.append((normalized_score, reason, "direct"))
        
    # Ban-Pick Synergy
    for hero_id, score in indirect_details:
        other_name = get_hero_name(hero_id)
        
        if other_name is None:
            continue
        
        normalized_score = normalize_relationship_score(
            score, analysis_data["ban_pick_synergy"]
        )
        
        reason = get_ban_pick_synergy_reason(candidate_name, other_name, normalized_score)
        
        if reason is not None:
            evidence.append((normalized_score, reason, "indirect"))
        
    # Pick-Pick Counter
    for hero_id, score in response_details:
        other_name = get_hero_name(hero_id)
        
        if other_name is None:
            continue
        
        normalized_score = normalize_counter_relationship_score(
            score, analysis_data["draft_response_stats"]
        )
        
        reason = get_counter_reason(candidate_name, other_name, normalized_score)
        
        if reason is not None:
            evidence.append((normalized_score, reason, "response"))

    # Ban-Pick Counter
    for hero_id, score in ban_pick_response_details:
        other_name = get_hero_name(hero_id)
        
        if other_name is None:
            continue
        
        normalized_score = normalize_counter_relationship_score(
            score, analysis_data["ban_pick_response_stats"]
        )
        
        reason = get_ban_pick_counter_reason(candidate_name, other_name, normalized_score)
        
        if reason is not None:
            evidence.append((normalized_score, reason, "ban_pick_response"))

    if len(current_data) > 12:
        lane_matchup_details = current_data[12]
        for enemy_hero_id, matchup_score, games in lane_matchup_details:
            if abs(matchup_score - 50) < 5:
                continue
            other_name = get_hero_name(enemy_hero_id)
            if other_name is None:
                continue
            result = "favors" if matchup_score > 50 else "is unfavorable for"
            evidence.append(
                (
                    50 + abs(matchup_score - 50),
                    f"Historical same-lane results ({games:g} weighted games) {result} "
                    f"{candidate_name} against {other_name}; this is a match-win proxy, "
                    "not a direct laning-stat measure.",
                    "lane_matchup",
                )
            )

    if len(current_data) > 13:
        counterability_penalty = current_data[13]
        if (
            counterability_penalty is not None
            and counterability_penalty >= 0.5
        ):
            evidence.append(
                (
                    50 + min(counterability_penalty * 10, 40),
                    f"Historical draft responses suggest {candidate_name} may be "
                    f"vulnerable to later enemy picks (score penalty "
                    f"{counterability_penalty:.2f}).",
                    "counterability",
                )
            )
    
    evidence.sort(key=lambda x: x[0], reverse=True)        
    
    selected_evidence = []
    
    for score, reason, evidence_type in evidence:
        selected_evidence.append((score, reason))
        
        if len(selected_evidence) == 3:
            break
    
    return selected_evidence
