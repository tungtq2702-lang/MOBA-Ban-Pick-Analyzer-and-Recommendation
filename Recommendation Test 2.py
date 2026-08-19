import sqlite3

from recommendation import recommend_heroes_with_prediction
from matches_input import get_hero_id

connection = sqlite3.connect("aov.db")
cursor = connection.cursor()

mode = input("Mode (Tournament/Ranking): ").strip()
my_team = input("My Team (Blue/Red): ").strip()
my_lane = input("My Lane (DSL/JUG/MID/ADL/SUP): ").strip()

print("\nEnter drafted heroes one at a time. Press Enter on an empty line when finished.\n")

drafted_heroes = []

while True:
    hero_name = input("Hero: ").strip()
    
    if hero_name == "":
        break
    
    drafted_heroes.append(hero_name)
    
drafted_hero_ids = []

for hero_name in drafted_heroes:
    hero_id = get_hero_id(cursor, hero_name)
    
    if hero_id is None:
        print(f"Hero not found: {hero_name}")
        continue
    
    drafted_hero_ids.append(hero_id)
    
ally_picks = []
enemy_picks = []

if mode == "Tournament":
    BLUE_PICK_POSITIONS = {5, 8, 9, 16, 17}
    RED_PICK_POSITIONS = {6, 7, 10, 15, 18}
    
    for index, hero_id in enumerate(drafted_hero_ids):
        draft_position = index + 1
        
        if draft_position in BLUE_PICK_POSITIONS:
            if my_team == "Blue":
                ally_picks.append(hero_id)
            else:
                enemy_picks.append(hero_id)
        
        elif draft_position in RED_PICK_POSITIONS:
            if my_team == "Red":
                ally_picks.append(hero_id)
            else:
                enemy_picks.append(hero_id)
                
elif mode == "Ranking":
    BLUE_PICK_POSITIONS = {11, 14, 15, 18, 19}
    RED_PICK_POSITIONS = {12, 13, 16, 17, 20}
    
    for index, hero_id in enumerate(drafted_hero_ids):
        draft_position = index + 1
        
        if draft_position in BLUE_PICK_POSITIONS:
            if my_team == "Blue":
                ally_picks.append(hero_id)
            else:
                enemy_picks.append(hero_id)
        
        elif draft_position in RED_PICK_POSITIONS:
            if my_team == "Red":
                ally_picks.append(hero_id)
            else:
                enemy_picks.append(hero_id)
                
recommendations = recommend_heroes_with_prediction(mode, drafted_hero_ids, ally_picks, enemy_picks, drafted_hero_ids, my_lane, cursor)

print("\nTop Recommendations:\n")

for rank, (hero_id, hero_name, score) in enumerate(recommendations, start=1):
    print(f"{rank}. {hero_name} ({score})")

connection.close()