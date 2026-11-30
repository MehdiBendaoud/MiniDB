import json
import os
import shutil

from config import _compact
from database import Database
from errors import StorageError


def save_database(db, path):
    data = db.to_dict()
    temp_path = path + ".tmp"
    try:
        with open(temp_path, "w", encoding="utf-8") as f:
            text = json.dumps(data, indent=2, ensure_ascii=False)
            f.write(_compact(text))
        if os.path.exists(path):
            shutil.copy2(path, path + ".bak")
        os.replace(temp_path, path)
    except OSError as e:
        raise StorageError(f"Could not save to '{path}': {e}")
    
    
def load_database(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return Database.from_dict(data)
    except FileNotFoundError:
        raise StorageError(f"File '{path}' does not exist.")
    except (json.JSONDecodeError, KeyError, TypeError, ValueError) as e:
        raise StorageError(f"File '{path}' is corrupted or invalid: {e!r}")
    except OSError as e:
        raise StorageError(f"Could not read '{path}': {e}")