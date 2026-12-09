from copy import deepcopy

from config import DATABASE_DIR
from errors import StorageError
from shell import run_shell
from database_files import (
    database_exists,
    database_filename as _database_filename,
    list_database_files,
    open_or_create_database,
)


def _show_available_databases():
    available = list_database_files()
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


def _open_database(name, filename):
    db, status = open_or_create_database(name, filename)
    db._shell_saved_snapshot = deepcopy(db.to_dict())
    if status == "loaded":
        print(f"> loaded {db.name} from {db.path} ({len(db.tables)} table(s)).")
    elif status == "imported":
        print(f"> imported existing database to {db.path}.")
    else:
        print(f"> created database '{name}' at {db.path}.")
    return db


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

        if not database_exists(filename):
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
