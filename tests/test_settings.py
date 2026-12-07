import json
import os
import tempfile
import unittest

from settings import AppSettings, load_settings, save_settings


class TestSettings(unittest.TestCase):
    def test_missing_settings_file_returns_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "settings.json")

            settings = load_settings(path)

        self.assertEqual(settings, AppSettings())

    def test_settings_are_saved_and_loaded(self):
        settings = AppSettings(
            theme="dark",
            font_size=14,
            confirm_before_delete_drop=False,
            autosave=True,
            reopen_last_database=True,
            last_database="archive",
        )
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "settings.json")

            save_settings(settings, path)
            loaded = load_settings(path)

        self.assertEqual(loaded, settings)

    def test_invalid_settings_are_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "settings.json")
            with open(path, "w", encoding="utf-8") as settings_file:
                json.dump({"font_size": 30}, settings_file)

            with self.assertRaisesRegex(ValueError, "Font size"):
                load_settings(path)

    def test_invalid_json_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "settings.json")
            with open(path, "w", encoding="utf-8") as settings_file:
                settings_file.write("{")

            with self.assertRaisesRegex(ValueError, "invalid JSON"):
                load_settings(path)


if __name__ == "__main__":
    unittest.main()
