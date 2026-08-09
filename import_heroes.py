import pandas as pd
import sqlite3

def import_heroes():
    heroes_df = pd.read_excel("Heroes_Table_Excel.xlsx")
    heroes = list(heroes_df.itertuples(index=False,name=None))
    
    connection = sqlite3.connect("test2.db")
    cursor = connection.cursor()
    
    cursor.executemany("""INSERT OR IGNORE INTO Heroes_Table (HeroID, HeroName, Lane) VALUES (?, ?, ?)""", heroes)
    
    connection.commit()
    connection.close()