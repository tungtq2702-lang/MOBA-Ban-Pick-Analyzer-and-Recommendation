import sqlite3
from pathlib import Path


DATABASE_PATH = Path(__file__).resolve().parents[2] / "data" / "aov-v0.db"

def create_database():
    connection = sqlite3.connect(DATABASE_PATH)
    
    connection.execute("PRAGMA foreign_keys = ON")
    
    cursor = connection.cursor()
    
    # foundation tables
    
    create_heroes_table = """CREATE TABLE IF NOT EXISTS
    Heroes_Table (HeroID INTEGER PRIMARY KEY, HeroName TEXT, Lane TEXT)"""
    
    create_tournaments_table = """CREATE TABLE IF NOT EXISTS 
    Tournaments_Table (TournamentID INTEGER PRIMARY KEY, TournamentName TEXT, StartDate TEXT, EndDate TEXT)"""
    
    cursor.execute(create_heroes_table)
    cursor.execute(create_tournaments_table)
    
    # raw data tables
    
    create_matches_table = """CREATE TABLE IF NOT EXISTS 
    Matches_Table (MatchID INTEGER PRIMARY KEY, TournamentID INTEGER, Winner TEXT, Date TEXT, 
    FOREIGN KEY(TournamentID) REFERENCES Tournaments_Table(TournamentID))"""
    
    create_draft_events_table = """CREATE TABLE IF NOT EXISTS 
    Draft_Events_Table (Draft_EventID INTEGER PRIMARY KEY, MatchID INTEGER, HeroID INTEGER, Side TEXT CHECK(Side IN ('Blue', 'Red')), Action TEXT CHECK(Action IN ('Pick', 'Ban')), Draft_Order INTEGER, 
    FOREIGN KEY(MatchID) REFERENCES Matches_Table(MatchID), 
    FOREIGN KEY(HeroID) REFERENCES Heroes_Table (HeroID))"""
    
    cursor.execute(create_matches_table)
    cursor.execute(create_draft_events_table)
    
    # generated statistics tables
    
    create_hero_stats_table = """CREATE TABLE IF NOT EXISTS 
    Hero_Stats_Table (HeroID INTEGER PRIMARY KEY, Presence INTEGER, Wins INTEGER, Blue_Presence INTEGER, Blue_Wins INTEGER, Red_Presence INTEGER, Red_Wins INTEGER, 
    FOREIGN KEY (HeroID) REFERENCES Heroes_Table (HeroID))"""
    
    create_synergy_table = """CREATE TABLE IF NOT EXISTS 
    Synergy_Table (SynergyID INTEGER PRIMARY KEY, Hero1ID INTEGER, Hero2ID INTEGER, Games INTEGER, Wins INTEGER, 
    FOREIGN KEY (Hero1ID) REFERENCES Heroes_Table(HeroID), 
    FOREIGN KEY (Hero2ID) REFERENCES Heroes_Table(HeroID))"""
    
    create_counter_table = """CREATE TABLE IF NOT EXISTS 
    Counter_Table (CounterID INTEGER PRIMARY KEY, HeroID INTEGER, Enemy_HeroID INTEGER, Games INTEGER, Wins INTEGER, 
    FOREIGN KEY (HeroID) REFERENCES Heroes_Table(HeroID), 
    FOREIGN KEY (Enemy_HeroID) REFERENCES Heroes_Table(HeroID))"""
    
    cursor.execute(create_hero_stats_table)
    cursor.execute(create_synergy_table)
    cursor.execute(create_counter_table)
    
    connection.commit()
    connection.close()