import os
from config import DEFAULT_PATH
from database import Database
from errors import StorageError
from shell import run_shell
from storage import load_database

if __name__ == "__main__":
    if os.path.exists(DEFAULT_PATH):
        try:
            db = load_database(DEFAULT_PATH)
        except StorageError as e:
            print(f"Error: {e}")
            raise SystemExit(1)   # don't start empty, or SAVE would overwrite a damaged file
        print(f"> loaded {db.name} from {DEFAULT_PATH} ({len(db.tables)} table(s)).")
    else:
        db = Database("minidb")
    run_shell(db)