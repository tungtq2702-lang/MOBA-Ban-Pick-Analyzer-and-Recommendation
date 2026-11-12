import pandas as pd
import sqlite3
from pathlib import Path


PROJECT_DIRECTORY = Path(__file__).resolve().parents[2]
DATABASE_PATH = PROJECT_DIRECTORY / "data" / "aov-v0.db"
WORKBOOK_PATH = PROJECT_DIRECTORY / "imports" / "AOV_Data.xlsx"

def import_heroes():
    heroes_df = pd.read_excel(WORKBOOK_PATH, sheet_name="Heroes")
    heroes = list(heroes_df.itertuples(index=False,name=None))
    
    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()
    
    cursor.execute("DELETE FROM Heroes_Table")
    cursor.executemany("""INSERT OR IGNORE INTO Heroes_Table (HeroID, HeroName, Lane) VALUES (?, ?, ?)""", heroes)
    
    connection.commit()
    connection.close()