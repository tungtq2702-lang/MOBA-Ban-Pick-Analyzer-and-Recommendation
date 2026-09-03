import pandas as pd
import sqlite3

def import_heroes():
    heroes_df = pd.read_excel("excel/AOV_Data.xlsx", sheet_name="Heroes")
    heroes = list(heroes_df.itertuples(index=False,name=None))
    
    connection = sqlite3.connect("aov.db")
    cursor = connection.cursor()
    
    #cursor.execute("DELETE FROM Heroes_Table")
    cursor.executemany("""INSERT OR IGNORE INTO Heroes_Table (HeroID, HeroName, Lane) VALUES (?, ?, ?)""", heroes)
    
    connection.commit()
    connection.close()