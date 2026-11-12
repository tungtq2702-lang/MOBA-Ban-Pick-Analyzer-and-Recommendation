import pandas as pd
import sqlite3
from pathlib import Path


PROJECT_DIRECTORY = Path(__file__).resolve().parents[2]
DATABASE_PATH = PROJECT_DIRECTORY / "data" / "aov-v0.db"
WORKBOOK_PATH = PROJECT_DIRECTORY / "imports" / "AOV_Data.xlsx"

def import_tournaments():
    tournaments_df = pd.read_excel(WORKBOOK_PATH, sheet_name="Tournaments")
    tournaments = list(tournaments_df.itertuples(index=False,name=None))
    
    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()
    
    cursor.executemany("""INSERT OR IGNORE INTO Tournaments_Table (TournamentID, TournamentName, StartDate, EndDate) VALUES (?, ?, ?, ?)""", tournaments)
    
    connection.commit()
    connection.close()