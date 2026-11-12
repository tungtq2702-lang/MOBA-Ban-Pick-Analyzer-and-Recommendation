import sqlite3
from datetime import date, datetime
from pathlib import Path


PROJECT_DIRECTORY = Path(__file__).resolve().parents[2]
DATABASE_PATH = PROJECT_DIRECTORY / "data" / "aov-v0.db"

LANES = ("DSL", "JUG", "MID", "ADL", "SUP")

DRAFT_ORDER = (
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
    ("Red", "Pick"),
)

REQUIRED_TABLES = {
    "Heroes_Table",
    "Tournaments_Table",
    "Matches_Table",
    "Draft_Events_Table",
}


def _connect(database_path):
    connection = sqlite3.connect(database_path)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def validate_database(database_path=DATABASE_PATH):
    if not Path(database_path).is_file():
        raise FileNotFoundError(f"Database not found: {database_path}")

    connection = _connect(database_path)
    try:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        missing_tables = REQUIRED_TABLES - tables
        if missing_tables:
            missing = ", ".join(sorted(missing_tables))
            raise ValueError(f"Database is missing required tables: {missing}")
    finally:
        connection.close()


def create_backup(database_path=DATABASE_PATH):
    validate_database(database_path)
    backup_directory = Path(database_path).resolve().parent / "backups"
    backup_directory.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup_path = backup_directory / f"aov-v0-{timestamp}.db"

    source = _connect(database_path)
    try:
        destination = sqlite3.connect(backup_path)
        try:
            source.backup(destination)
        finally:
            destination.close()
    except (OSError, sqlite3.Error):
        if backup_path.exists():
            backup_path.unlink()
        raise
    finally:
        source.close()

    return backup_path


def _write_transaction(operation, database_path=DATABASE_PATH):
    backup_path = create_backup(database_path)
    connection = _connect(database_path)
    try:
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            result = operation(connection)
    finally:
        connection.close()
    return result, backup_path


def get_heroes(database_path=DATABASE_PATH):
    validate_database(database_path)
    connection = _connect(database_path)
    try:
        return connection.execute(
            "SELECT HeroID, HeroName, Lane FROM Heroes_Table "
            "ORDER BY HeroName COLLATE NOCASE"
        ).fetchall()
    finally:
        connection.close()


def get_tournaments(database_path=DATABASE_PATH):
    validate_database(database_path)
    connection = _connect(database_path)
    try:
        return connection.execute(
            """
            SELECT TournamentID, TournamentName, StartDate, EndDate
            FROM Tournaments_Table
            ORDER BY StartDate DESC, TournamentID DESC
            """
        ).fetchall()
    finally:
        connection.close()


def get_recent_matches(limit=50, database_path=DATABASE_PATH):
    validate_database(database_path)
    connection = _connect(database_path)
    try:
        return connection.execute(
            """
            SELECT M.MatchID, T.TournamentName, M.Date, M.Winner
            FROM Matches_Table M
            LEFT JOIN Tournaments_Table T
                ON T.TournamentID = M.TournamentID
            ORDER BY M.MatchID DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    finally:
        connection.close()


def _validate_date(value, field_name):
    if not value:
        return
    try:
        parsed_date = date.fromisoformat(value)
    except ValueError as error:
        raise ValueError(f"{field_name} must use YYYY-MM-DD format.") from error
    if parsed_date.isoformat() != value:
        raise ValueError(f"{field_name} must use YYYY-MM-DD format.")


def update_hero_lane(hero_id, lane, database_path=DATABASE_PATH):
    if lane not in LANES:
        raise ValueError(f"Lane must be one of: {', '.join(LANES)}.")

    def update(connection):
        cursor = connection.execute(
            "UPDATE Heroes_Table SET Lane = ? WHERE HeroID = ?",
            (lane, hero_id),
        )
        if cursor.rowcount != 1:
            raise ValueError(f"Hero ID {hero_id} does not exist.")

    return _write_transaction(update, database_path)


def save_tournament(
    name,
    start_date,
    end_date,
    tournament_id=None,
    database_path=DATABASE_PATH,
):
    name = name.strip()
    if not name:
        raise ValueError("Tournament name is required.")
    _validate_date(start_date, "Start date")
    _validate_date(end_date, "End date")
    if start_date and end_date and start_date > end_date:
        raise ValueError("Start date must not be after end date.")

    def save(connection):
        if tournament_id is None:
            cursor = connection.execute(
                """
                INSERT INTO Tournaments_Table
                    (TournamentName, StartDate, EndDate)
                VALUES (?, ?, ?)
                """,
                (name, start_date or None, end_date or None),
            )
            return cursor.lastrowid

        cursor = connection.execute(
            """
            UPDATE Tournaments_Table
            SET TournamentName = ?, StartDate = ?, EndDate = ?
            WHERE TournamentID = ?
            """,
            (name, start_date or None, end_date or None, tournament_id),
        )
        if cursor.rowcount != 1:
            raise ValueError(f"Tournament ID {tournament_id} does not exist.")
        return tournament_id

    return _write_transaction(save, database_path)


def delete_tournament(tournament_id, database_path=DATABASE_PATH):
    def delete(connection):
        match_count = connection.execute(
            "SELECT COUNT(*) FROM Matches_Table WHERE TournamentID = ?",
            (tournament_id,),
        ).fetchone()[0]
        if match_count:
            raise ValueError(
                "This tournament has recorded matches and cannot be deleted."
            )

        cursor = connection.execute(
            "DELETE FROM Tournaments_Table WHERE TournamentID = ?",
            (tournament_id,),
        )
        if cursor.rowcount != 1:
            raise ValueError(f"Tournament ID {tournament_id} does not exist.")

    return _write_transaction(delete, database_path)


def save_match(
    tournament_id,
    match_date,
    winner,
    hero_ids,
    database_path=DATABASE_PATH,
):
    _validate_date(match_date, "Match date")
    if not match_date:
        raise ValueError("Match date is required.")
    if winner not in ("Blue", "Red"):
        raise ValueError("Winner must be Blue or Red.")
    if len(hero_ids) != len(DRAFT_ORDER):
        raise ValueError(f"Exactly {len(DRAFT_ORDER)} draft slots are required.")

    duplicate_ids = {hero_id for hero_id in hero_ids if hero_id is not None}
    if len(duplicate_ids) != sum(hero_id is not None for hero_id in hero_ids):
        raise ValueError("A hero cannot appear more than once in the draft.")

    for hero_id, (_, action) in zip(hero_ids, DRAFT_ORDER):
        if action == "Pick" and hero_id is None:
            raise ValueError("No Ban can only be used in ban slots.")

    def save(connection):
        tournament_exists = connection.execute(
            "SELECT 1 FROM Tournaments_Table WHERE TournamentID = ?",
            (tournament_id,),
        ).fetchone()
        if tournament_exists is None:
            raise ValueError("Select an existing tournament.")

        known_hero_ids = {
            row[0]
            for row in connection.execute("SELECT HeroID FROM Heroes_Table")
        }
        unknown_ids = {
            hero_id
            for hero_id in hero_ids
            if hero_id is not None and hero_id not in known_hero_ids
        }
        if unknown_ids:
            raise ValueError(
                "Unknown hero ID(s): " + ", ".join(map(str, sorted(unknown_ids)))
            )

        match_id = connection.execute(
            "SELECT COALESCE(MAX(MatchID), 0) + 1 FROM Matches_Table"
        ).fetchone()[0]
        event_id = connection.execute(
            "SELECT COALESCE(MAX(Draft_EventID), 0) + 1 "
            "FROM Draft_Events_Table"
        ).fetchone()[0]

        connection.execute(
            """
            INSERT INTO Matches_Table (MatchID, TournamentID, Winner, Date)
            VALUES (?, ?, ?, ?)
            """,
            (match_id, tournament_id, winner, match_date),
        )
        connection.executemany(
            """
            INSERT INTO Draft_Events_Table
                (Draft_EventID, MatchID, HeroID, Side, Action, Draft_Order)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    event_id + index,
                    match_id,
                    hero_id,
                    side,
                    action,
                    index + 1,
                )
                for index, (hero_id, (side, action)) in enumerate(
                    zip(hero_ids, DRAFT_ORDER)
                )
            ],
        )
        return match_id

    return _write_transaction(save, database_path)
