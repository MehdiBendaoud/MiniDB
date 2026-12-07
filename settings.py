from dataclasses import asdict, dataclass
import json
import os
from typing import Optional


SETTINGS_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "settings.json",
)


@dataclass
class AppSettings:
    theme: str = "light"
    font_size: int = 10
    confirm_before_delete_drop: bool = True
    autosave: bool = False
    reopen_last_database: bool = False
    last_database: Optional[str] = None


def _validate_settings(data):
    if not isinstance(data, dict):
        raise ValueError("Settings must be a JSON object.")

    known_fields = set(asdict(AppSettings()))
    unknown_fields = set(data) - known_fields
    if unknown_fields:
        raise ValueError(
            "Unknown settings: " + ", ".join(sorted(unknown_fields))
        )

    defaults = asdict(AppSettings())
    values = {**defaults, **data}
    if values["theme"] not in ("light", "dark"):
        raise ValueError("Theme must be 'light' or 'dark'.")
    if (
        type(values["font_size"]) is not int
        or not 8 <= values["font_size"] <= 24
    ):
        raise ValueError("Font size must be an integer from 8 to 24.")
    for name in (
        "confirm_before_delete_drop",
        "autosave",
        "reopen_last_database",
    ):
        if type(values[name]) is not bool:
            raise ValueError(f"Setting '{name}' must be true or false.")
    last_database = values["last_database"]
    if last_database is not None and (
        not isinstance(last_database, str)
        or not last_database.strip()
        or "/" in last_database
        or "\\" in last_database
    ):
        raise ValueError("Last database must be a database name.")
    return AppSettings(**values)


def load_settings(path=SETTINGS_PATH):
    try:
        with open(path, "r", encoding="utf-8") as settings_file:
            data = json.load(settings_file)
    except FileNotFoundError:
        return AppSettings()
    except json.JSONDecodeError as error:
        raise ValueError(f"Settings file '{path}' contains invalid JSON.") from error
    return _validate_settings(data)


def save_settings(settings, path=SETTINGS_PATH):
    if not isinstance(settings, AppSettings):
        raise TypeError("settings must be an AppSettings instance.")
    data = asdict(_validate_settings(asdict(settings)))
    temporary_path = path + ".tmp"
    try:
        with open(temporary_path, "w", encoding="utf-8") as settings_file:
            json.dump(data, settings_file, indent=2, ensure_ascii=False)
            settings_file.write("\n")
        os.replace(temporary_path, path)
    except OSError as error:
        try:
            os.remove(temporary_path)
        except FileNotFoundError:
            pass
        except OSError as cleanup_error:
            raise OSError(
                f"Could not save settings to '{path}': {error}; "
                f"could not remove temporary file '{temporary_path}': "
                f"{cleanup_error}"
            ) from error
        raise OSError(f"Could not save settings to '{path}': {error}") from error
