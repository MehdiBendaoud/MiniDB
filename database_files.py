import os

from config import DATABASE_DIR, LEGACY_DEFAULT_PATH
from database import Database
from errors import StorageError
from storage import load_database, save_database


def database_filename(selection):
    name = selection.strip()
    if name.lower().endswith(".json"):
        name = name[:-5]
    if (
        not name
        or name in (".", "..")
        or "/" in name
        or "\\" in name
        or "\0" in name
        or any(character in name for character in '<>:"|?*')
        or name.endswith((".", " "))
    ):
        raise ValueError("Enter a valid database file name, not a path.")
    return name, name + ".json"


def database_identifier(database):
    path = getattr(database, "path", None)
    if path:
        filename = os.path.basename(path)
        if filename.lower().endswith(".json"):
            return filename[:-5]
    return database.name


def list_database_files():
    os.makedirs(DATABASE_DIR, exist_ok=True)
    return sorted(
        filename
        for filename in os.listdir(DATABASE_DIR)
        if filename.lower().endswith(".json")
        and os.path.isfile(os.path.join(DATABASE_DIR, filename))
    )


def database_exists(filename):
    path = os.path.join(DATABASE_DIR, filename)
    if os.path.exists(path):
        return True
    return (
        filename.lower() == "minidb.json"
        and os.path.isfile(LEGACY_DEFAULT_PATH)
    )


def open_database(name, filename):
    path = os.path.join(DATABASE_DIR, filename)
    if os.path.exists(path):
        return load_database(path)
    if filename.lower() == "minidb.json" and os.path.isfile(LEGACY_DEFAULT_PATH):
        db = load_database(LEGACY_DEFAULT_PATH)
        save_database(db, path)
        db.path = path
        return db
    raise StorageError(f"File '{path}' does not exist.")


def create_database(name, filename):
    path = os.path.join(DATABASE_DIR, filename)
    if os.path.exists(path):
        raise StorageError(f"Database file '{path}' already exists.")
    db = Database(name)
    save_database(db, path)
    db.path = path
    return db


def open_or_create_database(name, filename):
    if database_exists(filename):
        target_exists = os.path.exists(os.path.join(DATABASE_DIR, filename))
        db = open_database(name, filename)
        return db, "loaded" if target_exists else "imported"
    return create_database(name, filename), "created"
