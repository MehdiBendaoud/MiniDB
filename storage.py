import json
import os
import shutil

from config import _compact
from database import Database
from errors import StorageError


def save_database(db, path):
    data = db.to_dict()
    text = _compact(json.dumps(data, indent=2, ensure_ascii=False))
    temp_path = path + ".tmp"
    try:
        with open(temp_path, "w", encoding="utf-8") as f:
            f.write(text)
        if os.path.exists(path):
            shutil.copy2(path, path + ".bak")
        os.replace(temp_path, path)
    except OSError as e:
        try:
            os.remove(temp_path)
        except FileNotFoundError:
            pass
        except OSError as cleanup_error:
            raise StorageError(
                f"Could not save to '{path}': {e}; could not remove temporary "
                f"file '{temp_path}': {cleanup_error}"
            ) from e
        raise StorageError(f"Could not save to '{path}': {e}") from e
    
    
def load_database(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        db = Database.from_dict(data)
        db.path = path
        return db
    except FileNotFoundError:
        raise StorageError(f"File '{path}' does not exist.")
    except (AttributeError, KeyError, TypeError, ValueError) as e:
        raise StorageError(f"File '{path}' is corrupted or invalid: {e!r}")
    except OSError as e:
        raise StorageError(f"Could not read '{path}': {e}")