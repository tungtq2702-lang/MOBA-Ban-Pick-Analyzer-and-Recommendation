import sqlite3
from pathlib import Path

DATABASE_PATH = Path(__file__).resolve().parents[2] / "data" / "aov-v0.db"

#Draft Order
DRAFT_ORDER = [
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

def get_next_match_id(cursor):
    cursor.execute("""SELECT COALESCE(MAX(MatchID), 0) + 1 FROM Matches_Table""")
    return cursor.fetchone()[0]

def get_next_draft_event_id(cursor):
    cursor.execute("""SELECT COALESCE(MAX(Draft_EventID), 0) + 1 FROM Draft_Events_Table""")
    return cursor.fetchone()[0]

def get_hero_id(cursor, hero_name):
    hero_name = (hero_name.replace("’", "'").strip())
    cursor.execute("""SELECT HeroID FROM Heroes_Table WHERE LOWER(HeroName) = LOWER(?)""", (hero_name,))
    result = cursor.fetchone()
    if result is None:
        return None
    return result[0]

def collect_match():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.execute("PRAGMA foreign_keys = ON")
    cursor = connection.cursor()
    
    try:
        match_id = get_next_match_id(cursor)
        draft_event_id = get_next_draft_event_id(cursor)
        
        user_input = input()
        
        values = [
            value.strip()
            for value in user_input.split(",")
        ]
        
        if len(values) != 20:
            return
        
        hero_names = values[:18]
        winner = values[18].capitalize()
        match_date = values[19]
        
        if winner not in ("Blue", "Red"):
            return
        
        draft_events = []
        
        for draft_number, (side, action) in enumerate(DRAFT_ORDER, start=1):
            hero_name = hero_names[draft_number - 1]
            hero_id = get_hero_id(cursor, hero_name)
            
            if hero_id is None:
                return
            
            draft_events.append(
                (
                    draft_event_id, 
                    match_id, 
                    hero_id, 
                    side, 
                    action, 
                    draft_number
                )    
            )
            draft_event_id += 1
            
        cursor.execute("""INSERT INTO Matches_Table (MatchID, TournamentID, Winner, Date) VALUES (?, ?, ?, ?)""", (match_id, 3, winner, match_date))
        cursor.executemany("""INSERT INTO Draft_Events_Table (Draft_EventID, MatchID, HeroID, Side, Action, Draft_Order) VALUES (?, ?, ?, ?, ?, ?)""", draft_events)
        
        connection.commit()
    
    except Exception:
        connection.rollback()
        
    finally:
        connection.close()
    
    
    
    
    