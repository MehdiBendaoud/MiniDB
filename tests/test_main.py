import os
import tempfile
import unittest
from unittest.mock import patch

import main
from database import Database
from storage import load_database, save_database


class TestDatabaseSelection(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.database_dir = os.path.join(self.tmp.name, "databases")
        self.legacy_path = os.path.join(self.tmp.name, "minidb.json")
        self.patches = (
            patch("main.DATABASE_DIR", self.database_dir),
            patch("database_files.DATABASE_DIR", self.database_dir),
            patch("database_files.LEGACY_DEFAULT_PATH", self.legacy_path),
        )
        for active_patch in self.patches:
            active_patch.start()
            self.addCleanup(active_patch.stop)
        self.addCleanup(self.tmp.cleanup)

    def _run_startup(self, selection):
        opened = []

        def finish_shell(db):
            opened.append(db)
            return "quit", None

        with patch("builtins.input", return_value=selection):
            with patch("main.run_shell", side_effect=finish_shell):
                result = main.main()
        self.assertEqual(result, 0)
        self.assertEqual(len(opened), 1)
        return opened[0]

    def _run_with_actions(self, selections, actions):
        opened = []

        def shell_with_actions(db):
            opened.append(db)
            return actions.pop(0)

        with patch("builtins.input", side_effect=selections):
            with patch("main.run_shell", side_effect=shell_with_actions):
                result = main.main()
        return result, opened

    def test_new_database_is_created_in_database_folder(self):
        db = self._run_startup("projects")

        path = os.path.join(self.database_dir, "projects.json")
        self.assertTrue(os.path.isfile(path))
        self.assertEqual(db.name, "projects")
        self.assertEqual(db.path, path)
        self.assertEqual(load_database(path).tables, {})

    def test_existing_database_is_loaded(self):
        path = os.path.join(self.database_dir, "archive.json")
        os.makedirs(self.database_dir)
        existing = Database("archive")
        existing.create_table("users", [("id", int)])
        save_database(existing, path)

        db = self._run_startup("archive.json")

        self.assertEqual(db.name, "archive")
        self.assertEqual(db.path, path)
        self.assertIn("users", db.tables)

    def test_legacy_default_database_is_imported(self):
        legacy = Database("minidb")
        legacy.create_table("users", [("id", int)])
        save_database(legacy, self.legacy_path)

        db = self._run_startup("minidb")

        migrated_path = os.path.join(self.database_dir, "minidb.json")
        self.assertTrue(os.path.isfile(migrated_path))
        self.assertIn("users", db.tables)

    def test_path_selection_is_rejected_and_prompted_again(self):
        result, opened = self._run_with_actions(
            ["../outside", "safe"], [("quit", None)]
        )

        self.assertEqual(result, 0)
        expected_path = os.path.join(self.database_dir, "safe.json")
        self.assertEqual(opened[0].path, expected_path)
        self.assertFalse(os.path.exists(os.path.join(self.tmp.name, "outside.json")))

    def test_exit_returns_to_database_selection(self):
        result, opened = self._run_with_actions(
            ["first", "second"],
            [("choose", None), ("quit", None)],
        )

        self.assertEqual(result, 0)
        self.assertEqual([db.name for db in opened], ["first", "second"])

    def test_exit_to_opens_existing_database(self):
        os.makedirs(self.database_dir)
        existing = Database("second")
        save_database(existing, os.path.join(self.database_dir, "second.json"))

        result, opened = self._run_with_actions(
            ["first"],
            [("switch", "second"), ("quit", None)],
        )

        self.assertEqual(result, 0)
        self.assertEqual([db.name for db in opened], ["first", "second"])

    def test_exit_to_confirms_and_creates_missing_database(self):
        result, opened = self._run_with_actions(
            ["first", "y"],
            [("switch", "second"), ("quit", None)],
        )

        self.assertEqual(result, 0)
        self.assertEqual([db.name for db in opened], ["first", "second"])
        self.assertTrue(
            os.path.isfile(os.path.join(self.database_dir, "second.json"))
        )

    def test_declined_exit_to_creation_keeps_current_database_open(self):
        result, opened = self._run_with_actions(
            ["first", "n"],
            [("switch", "second"), ("quit", None)],
        )

        self.assertEqual(result, 0)
        self.assertEqual(len(opened), 2)
        self.assertIs(opened[0], opened[1])
        self.assertFalse(
            os.path.exists(os.path.join(self.database_dir, "second.json"))
        )


if __name__ == "__main__":
    unittest.main()
