import pandas as pd
import sqlite3

def import_tournaments():
    tournaments_df = pd.read_excel("excel/AOV_Data.xlsx", sheet_name="Tournaments")
    tournaments = list(tournaments_df.itertuples(index=False,name=None))
    
    connection = sqlite3.connect("aov.db")
    cursor = connection.cursor()
    
    cursor.executemany("""INSERT OR IGNORE INTO Tournaments_Table (TournamentID, TournamentName, StartDate, EndDate) VALUES (?, ?, ?, ?)""", tournaments)
    
    connection.commit()
    connection.close()