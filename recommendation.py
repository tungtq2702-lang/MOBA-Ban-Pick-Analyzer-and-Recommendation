import sqlite3
from analysis import (build_hero_stats, build_pick_pick_synergy, build_ban_pick_synergy, build_draft_response_stats, build_ban_pick_response_stats)

hero_stats = build_hero_stats()
pick_pick_synergy = build_pick_pick_synergy()
ban_pick_synergy = build_ban_pick_synergy()
draft_response_stats = build_draft_response_stats()
ban_pick_response_stats = build_ban_pick_response_stats()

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
    for hero in hero_stats:
        if hero[0] == hero_id:
            return hero[1]
        
    return None

def get_hero_lane(hero_id):
    connection = sqlite3.connect("aov.db")
    cursor = connection.cursor()
    
    cursor.execute("""SELECT Lane FROM Heroes_Table WHERE HeroID = ?""", (hero_id,))
    result = cursor.fetchone()
    
    connection.close()
    
    if result:
        return result[0]
    
    return None

def get_draft_position(mode, current_draft):
    if mode == "Tournament":
        return TOURNAMENT_ORDER[len(current_draft)]
    
    return RANKING_ORDER[len(current_draft)]

def get_available_heroes(drafted_hero_ids, lane):
    available_heroes = []
    
    connection = sqlite3.connect("aov.db")
    cursor = connection.cursor()
    
    cursor.execute("""SELECT HeroID, HeroName FROM Heroes_Table WHERE Lane = ?""", (lane,))
    heroes = cursor.fetchall()
    
    connection.close()
    
    for hero_id, hero_name in heroes:
        if hero_id not in drafted_hero_ids:
            available_heroes.append((hero_id, hero_name))
        
    return available_heroes

def calculate_hero_strength_score(hero_id):
    pick_rates = []
    ban_rates = []
    win_rates = []
    
    for hero in hero_stats:
        pick_rates.append(hero[5])
        ban_rates.append(hero[6])
        win_rates.append(hero[7])
        
    min_pick_rate = min(pick_rates)
    max_pick_rate = max(pick_rates)
    min_ban_rate = min(ban_rates)
    max_ban_rate = max(ban_rates)
    min_win_rate = min(win_rates)
    max_win_rate = max(win_rates)
    
    for hero in hero_stats:
        if hero[0] == hero_id:
            pick_rate = hero[5]
            ban_rate = hero[6]
            win_rate = hero[7]
            
            if max_pick_rate == min_pick_rate:
                normalized_pick_rate = 0
            else:
                normalized_pick_rate = (pick_rate - min_pick_rate) / (max_pick_rate - min_pick_rate) * 100
            
            if max_ban_rate == min_ban_rate:
                normalized_ban_rate = 0
            else:
                normalized_ban_rate = (ban_rate - min_ban_rate) / (max_ban_rate - min_ban_rate) * 100
                
            if max_win_rate == min_win_rate:
                normalized_win_rate = 0
            else:
                normalized_win_rate = (win_rate - min_win_rate) / (max_win_rate - min_win_rate) * 100
            
            strength_score = (normalized_ban_rate*0.5 + normalized_pick_rate*0.3 + normalized_win_rate*0.2)
            
            return strength_score
    
    return 0

def calculate_relationship_score(wins, games):
    win_rate = wins / games * 100
    
    return (wins*0.25 + win_rate*0.4 + games*0.35)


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
    all_scores = []
    
    for pair, data in relationship_data.items():
        wins = data["wins"]
        games = data["games"]
        
        relationship_score = calculate_relationship_score(wins, games)
        
        all_scores.append(relationship_score)
    
    if not all_scores:
        return 50
    
    all_scores.sort()
    
    if len(all_scores) == 1:
        return 50
    
    lower_count = 0
    
    for other_score in  all_scores:
        if other_score < score:
            lower_count += 1
    
    normalized_score = (lower_count / (len(all_scores) - 1)) * 100
    
    return normalized_score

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
    total_score = 0
    pair_count = 0
    details = []
    
    for enemy_hero_id in enemy_picks:
        pair = (candidate_hero_id, enemy_hero_id)
        
        if pair in draft_response_stats:
            games = draft_response_stats[pair]["games"]
            wins = draft_response_stats[pair]["wins"]
            
            relationship_score = calculate_relationship_score(wins, games)
            total_score += relationship_score
            pair_count += 1
            
            details.append((enemy_hero_id, relationship_score))
            
    if pair_count == 0:
        return 0, []
    
    return total_score / pair_count, details

def calculate_ban_pick_response_score(candidate_hero_id, enemy_picks):
    total_score = 0
    pair_count = 0
    details = []
    
    for enemy_hero_id in enemy_picks:
        pair = (candidate_hero_id, enemy_hero_id)
        
        if pair in ban_pick_response_stats:
            games = ban_pick_response_stats[pair]["games"]
            wins = ban_pick_response_stats[pair]["wins"]
            
            relationship_score = calculate_relationship_score(wins, games)
            total_score += relationship_score
            pair_count += 1
            
            details.append((enemy_hero_id, relationship_score))
        
    if pair_count == 0:
        return 0, []
    
    return total_score / pair_count, details   
    

def generate_hero_scores(mode, current_draft, ally_picks, enemy_picks, drafted_hero_ids, lane):
    available_heroes = get_available_heroes(drafted_hero_ids, lane)
    
    hero_scores = []
    
    for hero_id, hero_name in available_heroes:
        strength_score = (calculate_hero_strength_score(hero_id))
        direct_score, direct_details = (calculate_direct_synergy_score(hero_id, ally_picks))
        indirect_score, indirect_details = (calculate_indirect_synergy_score(hero_id, ally_picks))
        response_score, response_details = (calculate_response_score(hero_id, enemy_picks))
        ban_pick_response_score, ban_pick_response_details = (calculate_ban_pick_response_score(hero_id, enemy_picks))
        
        final_score = 0.75*(0.30*direct_score + 0.15*indirect_score + 0.40*response_score + 0.15*ban_pick_response_score) + 0.25*strength_score
        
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
                ban_pick_response_details
            )
        )
    
    return hero_scores

def recommend_heroes(mode, current_draft, ally_picks, enemy_picks, drafted_hero_ids, lane):
    hero_scores = generate_hero_scores(mode, current_draft, ally_picks, enemy_picks, drafted_hero_ids, lane)
    hero_scores.sort(key=lambda x: x[2], reverse=True)
    return hero_scores[:6]

def predict_future_draft(mode, current_draft, ally_picks, enemy_picks, drafted_hero_ids, my_lane, cursor):
    ALL_LANES = ["DSL", "JUG", "MID", "ADL", "SUP"]
    
    predicted_ally_picks = []
    predicted_enemy_picks = []
    
    ally_lanes = set()
    enemy_lanes = set()
    
    for hero_id in ally_picks:
        lane = get_hero_lane(hero_id)
        
        if lane:
            ally_lanes.add(lane)
            
    for hero_id in enemy_picks:
        lane = get_hero_lane(hero_id)
        
        if lane:
            enemy_lanes.add(lane)
    
    missing_ally_lanes = []
    
    for lane in ALL_LANES:
        if lane not in ally_lanes and lane != my_lane:
            missing_ally_lanes.append(lane)
    
    missing_enemy_lanes = []
    
    for lane  in ALL_LANES:
        if lane not in enemy_lanes:
            missing_enemy_lanes.append(lane)
            
    simulated_ally_picks = ally_picks.copy()
    simulated_enemy_picks = enemy_picks.copy()
    simulated_drafted_ids = drafted_hero_ids.copy()
    
    for lane in missing_ally_lanes:
        recommendations = recommend_heroes(mode, current_draft, simulated_ally_picks, simulated_enemy_picks, simulated_drafted_ids, lane)
        
        if recommendations:
            #hero_name = recommendations[0][0]
            #hero_id = get_hero_id(cursor, hero_name)
            hero_id = recommendations[0][0]
            
            if hero_id is not None:
                predicted_ally_picks.append(hero_id)
                simulated_ally_picks.append(hero_id)
                simulated_drafted_ids.append(hero_id)
                
    for lane in missing_enemy_lanes:
        recommendations = recommend_heroes(mode, current_draft, simulated_enemy_picks, simulated_ally_picks, simulated_drafted_ids, lane)
        
        if recommendations:
            #hero_name = recommendations[0][0]
            #hero_id = get_hero_id(cursor, hero_name)
            hero_id = recommendations[0][0]
            
            if hero_id is not None:
                predicted_enemy_picks.append(hero_id)
                simulated_enemy_picks.append(hero_id)
                simulated_drafted_ids.append(hero_id)
                
    return (predicted_ally_picks, predicted_enemy_picks)

CURRENT_DRAFT_WEIGHT = 0.70
FUTURE_DRAFT_WEIGHT = 0.30

def recommend_heroes_with_prediction(mode, current_draft, ally_picks, enemy_picks, drafted_hero_ids, lane, cursor):
    current_scores = generate_hero_scores(mode, current_draft, ally_picks, enemy_picks, drafted_hero_ids, lane)
    
    predicted_ally_picks, predicted_enemy_picks = (predict_future_draft(mode, current_draft, ally_picks, enemy_picks, drafted_hero_ids, lane, cursor))
    
    future_ally_picks = (ally_picks + predicted_ally_picks)
    future_enemy_picks = (enemy_picks + predicted_enemy_picks)
    
    future_scores = generate_hero_scores(mode, current_draft, future_ally_picks, future_enemy_picks, drafted_hero_ids, lane)
    
    merged_scores = {}
    
    for hero_data in current_scores:
        hero_id = hero_data[0]
        hero_name = hero_data[1]
        score = hero_data[2]
        
        merged_scores[hero_id] = {
            "hero_name": hero_name, 
            "current_score": score, 
            "current_data": hero_data, 
            "future_score": 0, 
            "future_data": None
        }
    
    for hero_data in future_scores:
        hero_id = hero_data[0]
        hero_name = hero_data[1]
        score = hero_data[2]
        
        if hero_id in merged_scores:
            merged_scores[hero_id]["future_score"] = score
            merged_scores[hero_id]["future_data"] = hero_data
        else:
            merged_scores[hero_id] = {
                "hero_name": hero_name, 
                "current_score": 0, 
                "current_data": None, 
                "future_score": score, 
                "future_data": hero_data
            }
    
    final_scores = []
    
    for hero_id, data in merged_scores.items():
        final_score = (data["current_score"]*CURRENT_DRAFT_WEIGHT + data["future_score"]*FUTURE_DRAFT_WEIGHT)
        
        final_scores.append(
            (
                hero_id, 
                data["hero_name"], 
                round(final_score, 2), 
                round(data["current_score"], 2), 
                round(data["future_score"], 2), 
                data["current_data"], 
                data["future_data"]
            )
        )
        
    final_scores.sort(key=lambda x: x[2], reverse=True)
        
    return final_scores[:6]

def get_recommendation_reasons(candidate_name, current_data, future_data):
    evidence = []
    
    if current_data is None:
        return evidence
    
    direct_details = current_data[8]
    indirect_details = current_data[9]
    response_details = current_data[10]
    ban_pick_response_details = current_data[11]
    
    # Pick-Pick Synergy
    for hero_id, score in direct_details:
        other_name = get_hero_name(hero_id)
        
        if other_name is None:
            continue
        
        normalized_score = normalize_relationship_score(score, pick_pick_synergy)
        
        reason = get_synergy_reason(candidate_name, other_name, normalized_score)
        
        if reason is not None:
            evidence.append((normalized_score, reason, "direct"))
        
    # Ban-Pick Synergy
    for hero_id, score in indirect_details:
        other_name = get_hero_name(hero_id)
        
        if other_name is None:
            continue
        
        normalized_score = normalize_relationship_score(score, ban_pick_synergy)
        
        reason = get_ban_pick_synergy_reason(candidate_name, other_name, normalized_score)
        
        if reason is not None:
            evidence.append((normalized_score, reason, "indirect"))
        
    # Pick-Pick Counter
    for hero_id, score in response_details:
        other_name = get_hero_name(hero_id)
        
        if other_name is None:
            continue
        
        normalized_score = normalize_relationship_score(score, draft_response_stats)
        
        reason = get_counter_reason(candidate_name, other_name, normalized_score)
        
        if reason is not None:
            evidence.append((normalized_score, reason, "response"))

    # Ban-Pick Counter
    for hero_id, score in ban_pick_response_details:
        other_name = get_hero_name(hero_id)
        
        if other_name is None:
            continue
        
        normalized_score = normalize_relationship_score(score, ban_pick_response_stats)
        
        reason = get_ban_pick_counter_reason(candidate_name, other_name, normalized_score)
        
        if reason is not None:
            evidence.append((normalized_score, reason, "ban_pick_response"))
    
    evidence.sort(key=lambda x: x[0], reverse=True)        
    
    selected_evidence = []
    
    for score, reason, evidence_type in evidence:
        selected_evidence.append((score, reason))
        
        if len(selected_evidence) == 3:
            break
    
    return selected_evidence
