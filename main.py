import os

from config import DATABASE_DIR, LEGACY_DEFAULT_PATH
from database import Database
from errors import StorageError
from shell import run_shell
from storage import load_database, save_database


def _database_filename(selection):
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


def _show_available_databases():
    available = sorted(
        filename
        for filename in os.listdir(DATABASE_DIR)
        if filename.lower().endswith(".json")
        and os.path.isfile(os.path.join(DATABASE_DIR, filename))
    )
    if available:
        print("Available databases: " + ", ".join(available))
    else:
        print("No databases found; enter a name to create one.")


def _choose_database():
    _show_available_databases()
    while True:
        try:
            selection = input("Database file to open or create: ")
        except (EOFError, KeyboardInterrupt):
            print()
            return None
        try:
            return _database_filename(selection)
        except ValueError as e:
            print(f"Error: {e}")


def _create_database(name, path):
    db = Database(name)
    save_database(db, path)
    db.path = path
    print(f"> created database '{name}' at {path}.")
    return db


def _open_database(name, filename):
    path = os.path.join(DATABASE_DIR, filename)
    if os.path.exists(path):
        db = load_database(path)
        print(f"> loaded {db.name} from {path} ({len(db.tables)} table(s)).")
        return db
    if filename.lower() == "minidb.json" and os.path.isfile(LEGACY_DEFAULT_PATH):
        db = load_database(LEGACY_DEFAULT_PATH)
        save_database(db, path)
        db.path = path
        print(f"> imported existing database to {path}.")
        return db
    return _create_database(name, path)


def _confirm_create_database(name):
    while True:
        try:
            choice = input(
                f"Database '{name}' does not exist. Create it? (y/n): "
            ).strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            return None
        if choice == "y":
            return True
        if choice == "n":
            return False
        print("> invalid input, please type y or n.")


def main():
    try:
        os.makedirs(DATABASE_DIR, exist_ok=True)
    except OSError as e:
        print(f"Error: Could not create database folder '{DATABASE_DIR}': {e}")
        return 1

    db = None
    while True:
        if db is None:
            try:
                selection = _choose_database()
            except OSError as e:
                print(f"Error: Could not list databases in '{DATABASE_DIR}': {e}")
                return 1
            if selection is None:
                return 0
            name, filename = selection
            try:
                db = _open_database(name, filename)
            except StorageError as e:
                print(f"Error: {e}")
                continue

        action, target = run_shell(db)
        if action == "quit":
            return 0
        if action == "choose":
            db = None
            continue
        if action != "switch":
            print(f"Error: Unknown shell action '{action}'.")
            return 1

        try:
            name, filename = _database_filename(target)
        except ValueError as e:
            print(f"Error: {e}")
            continue

        path = os.path.join(DATABASE_DIR, filename)
        if not os.path.exists(path) and not (
            filename.lower() == "minidb.json"
            and os.path.isfile(LEGACY_DEFAULT_PATH)
        ):
            confirmed = _confirm_create_database(name)
            if confirmed is None:
                return 0
            if not confirmed:
                print("> database switch cancelled.")
                continue
        try:
            db = _open_database(name, filename)
        except StorageError as e:
            print(f"Error: {e}")


if __name__ == "__main__":
    raise SystemExit(main())
