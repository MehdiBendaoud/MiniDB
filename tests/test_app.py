import unittest
from unittest.mock import patch

from app import _reopen_last_database
from database import Database
from database_files import database_identifier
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
        database.path = r"C:\dbs\external_name.json"
        settings = AppSettings(
            reopen_last_database=True,
            last_database=database_identifier(database),
        )

        self.assertEqual(database_identifier(database), "external_name")
        with patch("app.database_exists", return_value=True):
            with patch("app.open_database", return_value=database) as opened:
                self.assertIs(_reopen_last_database(settings), database)

        opened.assert_called_once_with("external_name", "external_name.json")


if __name__ == "__main__":
    unittest.main()
