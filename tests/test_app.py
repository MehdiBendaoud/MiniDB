import os
import unittest
from unittest.mock import patch

from app import (
    _choose_database_with_retry,
    _load_settings_with_fallback,
    _reopen_last_database,
    _reopen_last_database_with_fallback,
)
from database import Database
from database_files import database_identifier
from errors import StorageError
from settings import AppSettings


class TestStartupDatabaseSettings(unittest.TestCase):
    def test_reopens_last_database_when_enabled_and_available(self):
        database = Database("archive")
        settings = AppSettings(
            reopen_last_database=True,
            last_database="archive",
        )

        with patch("app.database_filename", return_value=("archive", "archive.json")):
            with patch("app.database_exists", return_value=True):
                with patch("app.open_database", return_value=database) as opened:
                    result = _reopen_last_database(settings)

        self.assertIs(result, database)
        opened.assert_called_once_with("archive", "archive.json")

    def test_missing_last_database_falls_back_to_picker(self):
        settings = AppSettings(
            reopen_last_database=True,
            last_database="archive",
        )

        with patch("app.database_filename", return_value=("archive", "archive.json")):
            with patch("app.database_exists", return_value=False):
                with patch("app.open_database") as opened:
                    result = _reopen_last_database(settings)

        self.assertIsNone(result)
        opened.assert_not_called()

    def test_does_not_reopen_when_setting_is_disabled(self):
        settings = AppSettings(last_database="archive")

        with patch("app.database_filename") as filename:
            self.assertIsNone(_reopen_last_database(settings))

        filename.assert_not_called()

    def test_database_identifier_uses_file_name_over_internal_name(self):
        database = Database("internal_name")
        database.path = os.path.join("dbs", "external_name.json")
        settings = AppSettings(
            reopen_last_database=True,
            last_database=database_identifier(database),
        )

        self.assertEqual(database_identifier(database), "external_name")
        with patch("app.database_exists", return_value=True):
            with patch("app.open_database", return_value=database) as opened:
                self.assertIs(_reopen_last_database(settings), database)

        opened.assert_called_once_with("external_name", "external_name.json")

    def test_bad_settings_warn_and_use_defaults(self):
        with patch("app.load_settings", side_effect=ValueError("broken JSON")):
            with patch("app.QMessageBox.warning") as warning:
                settings = _load_settings_with_fallback()

        self.assertEqual(settings, AppSettings())
        warning.assert_called_once()

    def test_bad_last_database_warns_and_falls_back_to_picker(self):
        settings = AppSettings(reopen_last_database=True)
        with patch(
            "app._reopen_last_database",
            side_effect=StorageError("corrupted database"),
        ):
            with patch("app.QMessageBox.warning") as warning:
                database = _reopen_last_database_with_fallback(settings)

        self.assertIsNone(database)
        warning.assert_called_once()

    def test_invalid_picker_entry_warns_and_reopens_the_picker(self):
        database = Database("archive")
        with patch(
            "app.choose_database",
            side_effect=[ValueError("invalid name"), database],
        ) as choose:
            with patch("app.QMessageBox.warning") as warning:
                result = _choose_database_with_retry()

        self.assertIs(result, database)
        self.assertEqual(choose.call_count, 2)
        warning.assert_called_once()


if __name__ == "__main__":
    unittest.main()
