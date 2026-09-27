import sqlite3
from itertools import combinations

def get_heroes(cursor):
    cursor.execute("""SELECT HeroID, HeroName FROM Heroes_Table""")
    return cursor.fetchall()

def get_pick_count(cursor, hero_id):
    cursor.execute("""SELECT COUNT(*) FROM Draft_Events_Table WHERE HeroID = ? AND Action = 'Pick'""", (hero_id,))
    return cursor.fetchone()[0]

def get_ban_count(cursor, hero_id):
    cursor.execute("""SELECT COUNT(*) FROM Draft_Events_Table WHERE HeroID = ? AND Action = 'Ban'""", (hero_id,))
    return cursor.fetchone()[0]

def get_win_count(cursor, hero_id):
    cursor.execute("""
        SELECT COUNT(*)
        FROM Draft_Events_Table D
        JOIN Matches_Table M
            ON D.MatchID = M.MatchID
        WHERE D.HeroID = ?
        AND D.Action = 'Pick'
        AND D.Side = M.Winner
    """, (hero_id,))
    
    return cursor.fetchone()[0]

def build_hero_stats():
    connection = sqlite3.connect("aov.db")
    cursor = connection.cursor()
    
    heroes = get_heroes(cursor)
    hero_stats = []
    total_matches = cursor.execute("""SELECT COUNT(*) FROM Matches_Table""").fetchone()[0]
    
    for hero_id, hero_name in heroes:
        pick_count = get_pick_count(cursor, hero_id)
        ban_count = get_ban_count(cursor, hero_id)
        win_count = get_win_count(cursor, hero_id)
        
        if pick_count > 0:
            win_rate = win_count / pick_count * 100
        else:
            win_rate = 0
        
        pick_rate = pick_count / (total_matches * 10) * 100
        ban_rate = ban_count / (total_matches * 8) * 100
        
        hero_stats.append(
            (
                hero_id, 
                hero_name, 
                pick_count, 
                ban_count, 
                win_count, 
                round(pick_rate, 2), 
                round(ban_rate, 2), 
                round(win_rate, 2)
            )
        )
        
    connection.close()
    
    return hero_stats

def build_pick_pick_synergy():
    connection = sqlite3.connect("aov.db")
    cursor = connection.cursor()
    
    pick_pick_synergy = {}
    
    cursor.execute("""SELECT MatchID, Winner FROM Matches_Table""")
    matches = cursor.fetchall()
    
    for match_id, winner in matches:
        for side in ("Blue", "Red"):
            cursor.execute("""
                SELECT HeroID 
                FROM Draft_Events_Table 
                WHERE MatchID = ? 
                AND Side = ? 
                AND Action = 'Pick' 
            """, (match_id, side))
            
            team = [row[0] for row in cursor.fetchall()]
            
            for pair in combinations(sorted(team), 2):
                if pair not in pick_pick_synergy:
                    pick_pick_synergy[pair] = {
                        "games": 0, 
                        "wins": 0
                    }
                pick_pick_synergy[pair]["games"] += 1
                
                if side == winner:
                    pick_pick_synergy[pair]["wins"] += 1
                
    connection.close()
    
    return pick_pick_synergy

def build_ban_pick_synergy():
    connection = sqlite3.connect("aov.db")
    cursor = connection.cursor()
    
    ban_pick_synergy = {}
    
    cursor.execute("""SELECT MatchID, Winner FROM Matches_Table""")
    matches = cursor.fetchall()
    
    for match_id, winner in matches:
        #Red_Ban, Blue_Pick
        cursor.execute("""
            SELECT HeroID 
            FROM Draft_Events_Table 
            WHERE MatchID = ? 
            AND Side = 'Red' 
            AND Action = 'Ban' 
            AND Draft_Order IN (11, 13)
        """, (match_id,))
        red_bans = [row[0] for row in cursor.fetchall()]
        
        cursor.execute("""
            SELECT HeroID 
            FROM Draft_Events_Table 
            WHERE MatchID = ? 
            AND Side = 'Blue' 
            AND Action = 'Pick' 
            AND Draft_Order IN (5, 8, 9)
        """, (match_id,))
        blue_picks = [row[0] for row in cursor.fetchall()]
    
        for ban_hero in red_bans:
            for pick_hero in blue_picks:
                pair = tuple(sorted((ban_hero, pick_hero)))
                
                if pair not in ban_pick_synergy:
                    ban_pick_synergy[pair] = {
                        "games": 0, 
                        "wins": 0
                    }
                
                ban_pick_synergy[pair]["games"] += 1
                
                if winner == "Red":
                    ban_pick_synergy[pair]["wins"] += 1
        
        #Blue_Ban, Red_Pick
        cursor.execute("""
            SELECT HeroID 
            FROM Draft_Events_Table 
            WHERE MatchID = ? 
            AND Side = 'Blue' 
            AND Action = 'Ban' 
            AND Draft_Order IN (12, 14)
        """, (match_id,))
        blue_bans = [row[0] for row in cursor.fetchall()]
        
        cursor.execute("""
            SELECT HeroID 
            FROM Draft_Events_Table 
            WHERE MatchID = ? 
            AND Side = 'Red' 
            AND Action = 'Pick' 
            AND Draft_Order IN (6, 7, 10)
        """, (match_id,))
        red_picks = [row[0] for row in cursor.fetchall()]
    
        for ban_hero in blue_bans:
            for pick_hero in red_picks:
                pair = tuple(sorted((ban_hero, pick_hero)))
                
                if pair not in ban_pick_synergy:
                    ban_pick_synergy[pair] = {
                        "games": 0, 
                        "wins": 0
                    }
                
                ban_pick_synergy[pair]["games"] += 1
                
                if winner == "Blue":
                    ban_pick_synergy[pair]["wins"] += 1
    
    connection.close()
    
    return ban_pick_synergy

def build_ban_pick_response_stats():
    connection = sqlite3.connect("aov.db")
    cursor = connection.cursor()
    
    ban_pick_response_stats = {}
    
    cursor.execute("""SELECT MatchID, Winner FROM Matches_Table""")
    matches = cursor.fetchall()
    
    for match_id, winner in matches:
        for side in ("Blue", "Red"):
            cursor.execute("""SELECT HeroID FROM Draft_Events_Table WHERE MatchID = ? AND Side = ? AND Action = 'Ban'""", (match_id, side))
            
            bans = [row[0] for row in cursor.fetchall()]
            
            cursor.execute("""SELECT HeroID FROM Draft_Events_Table WHERE MatchID = ? AND Side = ? AND Action = 'Pick'""", (match_id, side))
            
            picks = [row[0] for row in cursor.fetchall()]
            
            for ban_hero in bans:
                for pick_hero in picks:
                    pair = (ban_hero, pick_hero)
                    
                    if pair not in ban_pick_response_stats:
                        ban_pick_response_stats[pair] = {
                            "games": 0, 
                            "wins": 0
                        }
                        
                        ban_pick_response_stats[pair]["games"] += 1
                        
                    if side == winner:
                        ban_pick_response_stats[pair]["wins"] += 1
                        
    connection.close()
    
    return ban_pick_response_stats
            
DRAFT_RESPONSES = [
    (6, [5]), 
    (7, [5]), 
    
    (8, [6, 7]), 
    (9, [6, 7]), 
    
    (10, [5, 8, 9]), 
    (15, [5, 8, 9]), 
    
    (16, [6, 7, 10, 15]), 
    (17, [6, 7, 10, 15]), 
    
    (18, [5, 8, 9, 16, 17])
]

def build_draft_response_stats():
    connection = sqlite3.connect("aov.db")
    cursor = connection.cursor()
    
    draft_response_stats = {}
    
    cursor.execute("""SELECT MatchID, Winner FROM Matches_Table""")
    matches = cursor.fetchall()
    
    for match_id, winner in matches:
        cursor.execute("""
            SELECT Draft_Order, HeroID, Side 
            FROM Draft_Events_Table 
            WHERE MatchID = ? 
            AND Action = 'Pick'
            """, (match_id,))
            
        draft_data = {}
        
        for draft_order, hero_id, side in cursor.fetchall():
            draft_data[draft_order] = (hero_id, side)
        
        for response_order, observed_orders in DRAFT_RESPONSES:
            response_hero, response_side = draft_data[response_order]
            
            for observed_order in observed_orders:
                observed_hero = draft_data[observed_order]
                
                pair = (response_hero, observed_hero)
                
                if pair not in draft_response_stats:
                    draft_response_stats[pair] = {
                        "games": 0, 
                        "wins": 0
                    }
                
                draft_response_stats[pair]["games"] += 1
                
                if response_side == winner:
                    draft_response_stats[pair]["wins"] += 1
                
    connection.close()
    
    return draft_response_stats
    

    
    
    
    
    
