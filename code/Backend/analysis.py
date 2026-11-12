import sqlite3
from itertools import combinations
from pathlib import Path

DATABASE_PATH = Path(__file__).resolve().parents[2] / "data" / "aov-v0.db"

DRAFT_RESPONSES = [
    (6, [5]),
    (7, [5]),
    (8, [6, 7]),
    (9, [6, 7]),
    (10, [5, 8, 9]),
    (15, [5, 8, 9]),
    (16, [6, 7, 10, 15]),
    (17, [6, 7, 10, 15]),
    (18, [5, 8, 9, 16, 17]),
]

def _increment_relationship(stats, pair, is_win, weight):
    relationship = stats.setdefault(pair, {"games": 0, "wins": 0})
    relationship["games"] += weight
    if is_win:
        relationship["wins"] += weight


def build_analysis_data():
    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()
        cursor.execute("SELECT HeroID, HeroName, Lane FROM Heroes_Table")
        heroes = cursor.fetchall()

        recent_tournaments = cursor.execute(
            """
            SELECT TournamentID, MAX(date(Date)) AS LatestMatchDate
            FROM Matches_Table
            GROUP BY TournamentID
            ORDER BY LatestMatchDate DESC, TournamentID DESC
            LIMIT 2
            """
        ).fetchall()
        tournament_weights = {
            tournament_id: 1.0 if index == 0 else 0.5
            for index, (tournament_id, _) in enumerate(recent_tournaments)
        }

        matches = {}
        if tournament_weights:
            tournament_ids = tuple(tournament_weights)
            placeholders = ", ".join("?" for _ in tournament_ids)
            cursor.execute(
                f"""
                SELECT M.MatchID, M.Winner, M.TournamentID,
                       D.HeroID, D.Side, D.Action, D.Draft_Order
                FROM Matches_Table M
                LEFT JOIN Draft_Events_Table D ON D.MatchID = M.MatchID
                WHERE M.TournamentID IN ({placeholders})
                ORDER BY M.MatchID, D.Draft_Order
                """,
                tournament_ids,
            )

            for match_id, winner, tournament_id, hero_id, side, action, draft_order in cursor.fetchall():
                match = matches.setdefault(
                    match_id,
                    {
                        "winner": winner,
                        "weight": tournament_weights[tournament_id],
                        "events": [],
                    },
                )
                if hero_id is not None:
                    match["events"].append((hero_id, side, action, draft_order))
    finally:
        connection.close()

    hero_counts = {
        hero_id: {"picks": 0, "bans": 0, "wins": 0}
        for hero_id, _, _ in heroes
    }
    hero_lanes = {hero_id: lane for hero_id, _, lane in heroes}
    pick_pick_synergy = {}
    ban_pick_synergy = {}
    ban_pick_response_stats = {}
    draft_response_stats = {}
    draft_counterability_stats = {}
    lane_matchup_stats = {}

    for match in matches.values():
        winner = match["winner"]
        match_weight = match["weight"]
        events_by_order = {}
        picks_by_side = {"Blue": [], "Red": []}
        bans_by_side = {"Blue": [], "Red": []}

        for hero_id, side, action, draft_order in match["events"]:
            counts = hero_counts.setdefault(
                hero_id, {"picks": 0, "bans": 0, "wins": 0}
            )
            if action == "Pick":
                counts["picks"] += match_weight
                if side == winner:
                    counts["wins"] += match_weight
                picks_by_side[side].append(hero_id)
                events_by_order[draft_order] = (hero_id, side)
            elif action == "Ban":
                counts["bans"] += match_weight
                bans_by_side[side].append((hero_id, draft_order))

        for side in ("Blue", "Red"):
            for pair in combinations(sorted(picks_by_side[side]), 2):
                _increment_relationship(
                    pick_pick_synergy, pair, side == winner, match_weight
                )

        lane_picks_by_side = {
            side: {}
            for side in ("Blue", "Red")
        }
        for side in ("Blue", "Red"):
            for hero_id in picks_by_side[side]:
                lane = hero_lanes.get(hero_id)
                if lane:
                    lane_picks_by_side[side].setdefault(lane, []).append(hero_id)

        for lane in set(lane_picks_by_side["Blue"]) & set(lane_picks_by_side["Red"]):
            blue_heroes = lane_picks_by_side["Blue"][lane]
            red_heroes = lane_picks_by_side["Red"][lane]
            if len(blue_heroes) == 1 and len(red_heroes) == 1:
                blue_hero = blue_heroes[0]
                red_hero = red_heroes[0]
                _increment_relationship(
                    lane_matchup_stats,
                    (blue_hero, red_hero),
                    winner == "Blue",
                    match_weight,
                )
                _increment_relationship(
                    lane_matchup_stats,
                    (red_hero, blue_hero),
                    winner == "Red",
                    match_weight,
                )

        red_bans = [
            hero_id
            for hero_id, order in bans_by_side["Red"]
            if order in (11, 13)
        ]
        blue_picks = [
            hero_id
            for hero_id, side, action, order in match["events"]
            if side == "Blue" and action == "Pick" and order in (5, 8, 9)
        ]
        for ban_hero in red_bans:
            for pick_hero in blue_picks:
                _increment_relationship(
                    ban_pick_synergy,
                    tuple(sorted((ban_hero, pick_hero))),
                    winner == "Red",
                    match_weight,
                )

        blue_bans = [
            hero_id
            for hero_id, order in bans_by_side["Blue"]
            if order in (12, 14)
        ]
        red_picks = [
            hero_id
            for hero_id, side, action, order in match["events"]
            if side == "Red" and action == "Pick" and order in (6, 7, 10)
        ]
        for ban_hero in blue_bans:
            for pick_hero in red_picks:
                _increment_relationship(
                    ban_pick_synergy,
                    tuple(sorted((ban_hero, pick_hero))),
                    winner == "Blue",
                    match_weight,
                )

        for side in ("Blue", "Red"):
            for ban_hero, _ in bans_by_side[side]:
                for pick_hero in picks_by_side[side]:
                    _increment_relationship(
                        ban_pick_response_stats,
                        (ban_hero, pick_hero),
                        side == winner,
                        match_weight,
                    )

        for response_order, observed_orders in DRAFT_RESPONSES:
            response = events_by_order.get(response_order)
            if response is None:
                continue
            response_hero, response_side = response

            for observed_order in observed_orders:
                observed = events_by_order.get(observed_order)
                if observed is None:
                    continue
                observed_hero, _ = observed
                _increment_relationship(
                    draft_response_stats,
                    (response_hero, observed_hero),
                    response_side == winner,
                    match_weight,
                )
                _increment_relationship(
                    draft_counterability_stats,
                    (observed_order, observed_hero),
                    response_side == winner,
                    match_weight,
                )

    draft_counterability_baselines = {}
    for (observed_order, _), stats in draft_counterability_stats.items():
        baseline = draft_counterability_baselines.setdefault(
            observed_order,
            {"games": 0, "wins": 0},
        )
        baseline["games"] += stats["games"]
        baseline["wins"] += stats["wins"]

    total_matches = sum(match["weight"] for match in matches.values())
    hero_stats = []
    for hero_id, hero_name, _ in heroes:
        counts = hero_counts[hero_id]
        pick_count = counts["picks"]
        ban_count = counts["bans"]
        win_count = counts["wins"]
        pick_rate = pick_count / (total_matches * 10) * 100 if total_matches else 0
        ban_rate = ban_count / (total_matches * 8) * 100 if total_matches else 0
        win_rate = win_count / pick_count * 100 if pick_count else 0

        hero_stats.append(
            (
                hero_id,
                hero_name,
                pick_count,
                ban_count,
                win_count,
                round(pick_rate, 2),
                round(ban_rate, 2),
                round(win_rate, 2),
            )
        )

    return {
        "hero_stats": hero_stats,
        "hero_lanes": hero_lanes,
        "pick_pick_synergy": pick_pick_synergy,
        "ban_pick_synergy": ban_pick_synergy,
        "draft_response_stats": draft_response_stats,
        "ban_pick_response_stats": ban_pick_response_stats,
        "draft_counterability_stats": draft_counterability_stats,
        "draft_counterability_baselines": draft_counterability_baselines,
        "lane_matchup_stats": lane_matchup_stats,
    }


def build_hero_stats():
    return build_analysis_data()["hero_stats"]


def build_pick_pick_synergy():
    return build_analysis_data()["pick_pick_synergy"]


def build_ban_pick_synergy():
    return build_analysis_data()["ban_pick_synergy"]


def build_ban_pick_response_stats():
    return build_analysis_data()["ban_pick_response_stats"]


def build_draft_response_stats():
    return build_analysis_data()["draft_response_stats"]
