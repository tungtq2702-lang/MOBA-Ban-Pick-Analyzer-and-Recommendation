import sqlite3
from analysis import (build_hero_stats, build_pick_pick_synergy, build_ban_pick_synergy, build_draft_response_stats)
import random

hero_stats = build_hero_stats()
pick_pick_synergy = build_pick_pick_synergy()
ban_pick_synergy = build_ban_pick_synergy()
draft_response_stats = build_draft_response_stats()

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
    
    return (wins*0.5 + win_rate*0.3 + games*0.2)

def calculate_direct_synergy_score(candidate_hero_id, ally_picks):
    total_score = 0
    pair_count = 0
    
    for ally_hero_id in ally_picks:
        pair = tuple(sorted((candidate_hero_id, ally_hero_id)))
        
        if pair in pick_pick_synergy:
            games = pick_pick_synergy[pair]["games"]
            wins = pick_pick_synergy[pair]["wins"]
            
            relationship_score = calculate_relationship_score(wins, games)
            
            total_score += relationship_score
            pair_count += 1
        
    if pair_count == 0:
        return 0
            
    return total_score / pair_count

def calculate_indirect_synergy_score(candidate_hero_id, ally_picks):
    total_score = 0
    pair_count = 0
    
    for ally_hero_id in ally_picks:
        pair = tuple(sorted((candidate_hero_id, ally_hero_id)))
        
        if pair in ban_pick_synergy:
            games = ban_pick_synergy[pair]["games"]
            wins = ban_pick_synergy[pair]["wins"]
            
            relationship_score = calculate_relationship_score(wins, games)
            total_score += relationship_score
            pair_count += 1
             
    if pair_count == 0:
        return 0
    
    return total_score / pair_count

def calculate_response_score(candidate_hero_id, enemy_picks):
    total_score = 0
    pair_count = 0
    
    for enemy_hero_id in enemy_picks:
        pair = (candidate_hero_id, enemy_hero_id)
        
        if pair in draft_response_stats:
            games = draft_response_stats[pair]["games"]
            wins = draft_response_stats[pair]["wins"]
            
            relationship_score = calculate_relationship_score(wins, games)
            total_score += relationship_score
            pair_count += 1
            
    if pair_count == 0:
        return 0
    
    return total_score / pair_count

def generate_hero_scores(mode, current_draft, ally_picks, enemy_picks, drafted_hero_ids, lane):
    available_heroes = get_available_heroes(drafted_hero_ids, lane)
    
    hero_scores = []
    
    for hero_id, hero_name in available_heroes:
        strength_score = (calculate_hero_strength_score(hero_id))
        direct_score = (calculate_direct_synergy_score(hero_id, ally_picks))
        indirect_score = (calculate_indirect_synergy_score(hero_id, ally_picks))
        response_score = (calculate_response_score(hero_id, enemy_picks))
        
        final_score = (strength_score*0.2 + direct_score*0.3 + indirect_score*0.2 + response_score*0.3)
        
        hero_scores.append((hero_id, hero_name, round(final_score, 2)))
    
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

CURRENT_DRAFT_WEIGHT = random.uniform(0.60, 0.75)
FUTURE_DRAFT_WEIGHT = 1 - CURRENT_DRAFT_WEIGHT

def recommend_heroes_with_prediction(mode, current_draft, ally_picks, enemy_picks, drafted_hero_ids, lane, cursor):
    current_scores = generate_hero_scores(mode, current_draft, ally_picks, enemy_picks, drafted_hero_ids, lane)
    
    predicted_ally_picks, predicted_enemy_picks = (predict_future_draft(mode, current_draft, ally_picks, enemy_picks, drafted_hero_ids, lane, cursor))
    
    future_ally_picks = (ally_picks + predicted_ally_picks)
    future_enemy_picks = (enemy_picks + predicted_enemy_picks)
    
    future_scores = generate_hero_scores(mode, current_draft, future_ally_picks, future_enemy_picks, drafted_hero_ids, lane)
    
    merged_scores = {}
    
    for hero_id, hero_name, score in current_scores:
        merged_scores[hero_id] = {
            "hero_name": hero_name, 
            "current_score": score, 
            "future_score": 0
        }
    
    for hero_id, hero_name, score in future_scores:
        if hero_id in merged_scores:
            merged_scores[hero_id]["future_score"] = score
        else:
            merged_scores[hero_id] = {
                "hero_name": hero_name, 
                "current_score": 0, 
                "future_score": score
            }
    
    final_scores = []
    
    for hero_id, data in merged_scores.items():
        final_score = (data["current_score"]*CURRENT_DRAFT_WEIGHT + data["future_score"]*FUTURE_DRAFT_WEIGHT)
        
        final_scores.append((hero_id, data["hero_name"], round(final_score, 2)))
        
    final_scores.sort(key=lambda x: x[2], reverse=True)
        
    return final_scores[:6]