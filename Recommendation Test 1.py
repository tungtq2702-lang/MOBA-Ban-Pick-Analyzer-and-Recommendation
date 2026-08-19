import sqlite3

from matches_input import get_hero_id
from recommendation import recommend_heroes

mode = "Tournament"
lane = "DSL"

draft_names = [ "Y'bneth", "Dolia", "Lorion", "Rouie", "Alice", "Marja", "Billow", "TeeMee", "Flowborn (Marksman)", "Eland'orr", "Butterfly", "Goverra", "Sinestrea", "Zata", "Cresht"]
ally_pick_names = ["Alice", "TeeMee", "Flowborn (Marksman)"]
enemy_pick_names = ["Marja", "Billow", "Eland'orr", "Cresht"]

connection = sqlite3.connect("aov.db")
cursor = connection.cursor()

drafted_hero_ids = []

for hero_name in draft_names:
    hero_id = get_hero_id(cursor, hero_name)
    
    if hero_id is None:
        print(f"Hero not found: {hero_name}")
    else:
        drafted_hero_ids.append(hero_id)

ally_picks = []

for hero_name in ally_pick_names:
    hero_id = get_hero_id(cursor, hero_name)
    
    if hero_id is not None:
        ally_picks.append(hero_id)
        
enemy_picks = []

for hero_name in enemy_pick_names:
    hero_id = get_hero_id(cursor, hero_name)
    
    if hero_id is not None:
        enemy_picks.append(hero_id)
        
connection.close()

recommendations = recommend_heroes (mode, draft_names, ally_picks, enemy_picks, drafted_hero_ids, lane)

print("\nTop 6 Recommendations:")
print("-----------------------")

for rank, (hero_name, score) in enumerate(recommendations, start=1):
    print(f"{rank}. {hero_name} - {score}")