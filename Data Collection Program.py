from create_database import create_database
from import_heroes import import_heroes
from import_tournaments import import_tournaments
from matches_input import collect_match

create_database()
import_heroes()
import_tournaments()

while True:
    collect_match()
