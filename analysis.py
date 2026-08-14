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

def build_synergy_stats():
    connection = sqlite3.connect("aov.db")
    cursor = connection.cursor()
    
    synergy_stats = {}
    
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
                if pair not in synergy_stats:
                    synergy_stats[pair] = {
                        "games": 0, 
                        "wins": 0
                    }
                synergy_stats[pair]["games"] += 1
                
                if side == winner:
                    synergy_stats[pair]["wins"] += 1
                
    connection.close()
    
    return synergy_stats
