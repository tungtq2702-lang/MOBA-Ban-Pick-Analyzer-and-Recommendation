import os
import shutil
import sys
from pathlib import Path


def application_root():
    bundle_root = getattr(sys, "_MEIPASS", None)
    if bundle_root is not None:
        return Path(bundle_root)
    return Path(__file__).resolve().parents[2]


def resource_path(*parts):
    return application_root().joinpath(*parts)


def database_path():
    bundled_database = resource_path("data", "aov-v0.db")
    if not getattr(sys, "frozen", False):
        return bundled_database

    local_app_data = os.environ.get("LOCALAPPDATA")
    if not local_app_data:
        raise RuntimeError("The Windows LOCALAPPDATA directory is unavailable.")

    user_data_directory = Path(local_app_data) / "MOBA Draft Recommendation"
    user_data_directory.mkdir(parents=True, exist_ok=True)
    user_database = user_data_directory / "aov-v0.db"
    if not user_database.exists():
        temporary_database = user_data_directory / (
            f".aov-v0-{os.getpid()}.tmp"
        )
        try:
            shutil.copyfile(bundled_database, temporary_database)
            os.replace(temporary_database, user_database)
        finally:
            if temporary_database.exists():
                temporary_database.unlink()

    return user_database
