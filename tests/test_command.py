import os
import tempfile
import unittest
from unittest.mock import patch

from commands import (
    COMMANDS,
    cmd_create,
    cmd_delete,
    cmd_drop,
    cmd_help,
    cmd_insert,
    cmd_load,
    cmd_save,
    cmd_select,
)
from database import Database
from errors import ColumnError, TableExistsError, TableNotFoundError


class TestCommands(unittest.TestCase):
    def setUp(self):
        self.db = Database("minidb")

    def test_command_registry_contains_all_commands(self):
        self.assertEqual(
            set(COMMANDS),
            {"CREATE", "INSERT", "SELECT", "DELETE", "DROP", "HELP", "SAVE", "LOAD"}
        )

    def test_cmd_create_creates_table(self):
        cmd_create(self.db, ["users", "id:int", "name:str"])

        table = self.db.get_table("users")
        self.assertEqual(table.name, "users")
        self.assertEqual(table.columns, [("id", int), ("name", str)])

    def test_cmd_create_too_few_arguments_raises(self):
        with self.assertRaises(ValueError):
            cmd_create(self.db, ["users"])

    def test_cmd_create_invalid_column_definition_raises(self):
        with self.assertRaises(ValueError):
            cmd_create(self.db, ["users", "id"])

    def test_cmd_create_unknown_type_raises(self):
        with self.assertRaises(ValueError):
            cmd_create(self.db, ["users", "id:integer"])

    def test_cmd_create_duplicate_table_raises(self):
        cmd_create(self.db, ["users", "id:int"])

        with self.assertRaises(TableExistsError):
            cmd_create(self.db, ["users", "name:str"])

    def test_cmd_insert_converts_values_and_adds_row(self):
        cmd_create(self.db, ["users", "id:int", "name:str", "score:float"])

        cmd_insert(self.db, ["users", "1", "Alice", "9.5"])

        self.assertEqual(
            self.db.get_table("users").rows,
            [[1, "Alice", 9.5]]
        )

    def test_cmd_insert_adds_multiple_comma_separated_rows(self):
        cmd_create(self.db, ["users", "name:str", "age:int", "id:int"])

        cmd_insert(
            self.db,
            ["users", "john", "25", "1001", ",", "mia", "22", "1002"],
        )

        self.assertEqual(
            self.db.get_table("users").rows,
            [["john", 25, 1001], ["mia", 22, 1002]],
        )

    def test_cmd_insert_invalid_later_row_does_not_insert_any_rows(self):
        cmd_create(self.db, ["users", "id:int", "name:str"])

        with self.assertRaises(ColumnError):
            cmd_insert(
                self.db,
                ["users", "1", "Alice", ",", "2"],
            )

        self.assertEqual(self.db.get_table("users").rows, [])

    def test_cmd_insert_conversion_error_does_not_insert_earlier_rows(self):
        cmd_create(self.db, ["users", "id:int", "name:str"])

        with self.assertRaises(ValueError):
            cmd_insert(
                self.db,
                ["users", "1", "Alice", ",", "not-an-id", "Mia"],
            )

        self.assertEqual(self.db.get_table("users").rows, [])

    def test_cmd_insert_rejects_empty_rows(self):
        cmd_create(self.db, ["users", "id:int"])

        with self.assertRaises(ValueError):
            cmd_insert(self.db, ["users", "1", ","])

        self.assertEqual(self.db.get_table("users").rows, [])

    def test_cmd_insert_missing_table_raises(self):
        with self.assertRaises(TableNotFoundError):
            cmd_insert(self.db, ["missing", "1"])

    def test_cmd_insert_wrong_value_count_raises(self):
        cmd_create(self.db, ["users", "id:int", "name:str"])

        with self.assertRaises(ColumnError):
            cmd_insert(self.db, ["users", "1"])

    def test_cmd_select_calls_table_display(self):
        cmd_create(self.db, ["users", "id:int"])

        with patch.object(
            self.db.get_table("users"), "display", return_value=None
        ) as display:
            cmd_select(self.db, ["users"])

        display.assert_called_once_with()

    def test_cmd_select_wrong_argument_count_raises(self):
        with self.assertRaises(ValueError):
            cmd_select(self.db, [])

    def test_cmd_delete_by_row_removes_row(self):
        cmd_create(self.db, ["users", "id:int", "name:str"])
        cmd_insert(self.db, ["users", "1", "Ali"])
        cmd_insert(self.db, ["users", "2", "Sara"])

        cmd_delete(self.db, ["users", "ROW", "1"])

        self.assertEqual(
            self.db.get_table("users").rows,
            [[2, "Sara"]]
        )

    def test_cmd_delete_by_condition_removes_matching_rows(self):
        cmd_create(self.db, ["users", "id:int", "age:int"])
        cmd_insert(self.db, ["users", "1", "20"])
        cmd_insert(self.db, ["users", "2", "30"])

        cmd_delete(self.db, ["users", "WHERE", "age", ">=", "25"])

        self.assertEqual(
            self.db.get_table("users").rows,
            [[1, 20]]
        )

    def test_cmd_delete_invalid_usage_raises(self):
        cmd_create(self.db, ["users", "id:int"])

        with self.assertRaises(ValueError):
            cmd_delete(self.db, ["users", "INVALID"])

    def test_cmd_drop_confirmed_removes_table(self):
        cmd_create(self.db, ["users", "id:int"])

        with patch("builtins.input", return_value="y"):
            cmd_drop(self.db, ["users"])

        self.assertFalse(self.db.table_exist("users"))

    def test_cmd_drop_cancelled_keeps_table(self):
        cmd_create(self.db, ["users", "id:int"])

        with patch("builtins.input", return_value="n"):
            cmd_drop(self.db, ["users"])

        self.assertTrue(self.db.table_exist("users"))

    def test_cmd_drop_unknown_table_raises(self):
        with self.assertRaises(TableNotFoundError):
            cmd_drop(self.db, ["missing"])

    def test_cmd_help_lists_commands(self):
        with patch("builtins.print") as printed:
            cmd_help(self.db, [])

        output = " ".join(str(call.args[0]) for call in printed.call_args_list)
        self.assertIn("Available commands:", output)
        self.assertIn("CREATE", output)

    def test_cmd_help_specific_command(self):
        with patch("builtins.print") as printed:
            cmd_help(self.db, ["create"])

        output = " ".join(str(call.args[0]) for call in printed.call_args_list)
        self.assertIn("CREATE", output)
        self.assertIn("Usage:", output)

    def test_cmd_help_unknown_command_raises(self):
        with self.assertRaises(ValueError):
            cmd_help(self.db, ["unknown"])

    def test_cmd_help_too_many_arguments_raises(self):
        with self.assertRaises(ValueError):
            cmd_help(self.db, ["create", "users"])


class TestSaveLoadCommands(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Database("minidb")
        cmd_create(self.db, ["users", "id:int", "name:str"])
        cmd_insert(self.db, ["users", "1", "Ali"])

    def tearDown(self):
        self.tmp.cleanup()

    def test_cmd_save_creates_json_file(self):
        path = os.path.join(self.tmp.name, "backup")

        cmd_save(self.db, [path])

        self.assertTrue(os.path.exists(path + ".json"))

    def test_cmd_save_rejects_multiple_paths(self):
        with self.assertRaises(ValueError):
            cmd_save(self.db, ["one", "two"])

    def test_cmd_load_confirmed_replaces_database(self):
        path = os.path.join(self.tmp.name, "backup.json")
        cmd_save(self.db, [path])
        self.db.name = "changed"
        self.db.tables = {}

        with patch("builtins.input", return_value="y"):
            cmd_load(self.db, [path])

        self.assertEqual(self.db.name, "minidb")
        self.assertEqual(
            self.db.tables["users"].rows,
            [[1, "Ali"]]
        )

    def test_cmd_load_cancelled_keeps_database(self):
        path = os.path.join(self.tmp.name, "backup.json")
        cmd_save(self.db, [path])

        with patch("builtins.input", return_value="n"):
            cmd_load(self.db, [path])

        self.assertEqual(self.db.name, "minidb")
        self.assertIn("users", self.db.tables)

    def test_cmd_load_rejects_multiple_paths(self):
        with self.assertRaises(ValueError):
            cmd_load(self.db, ["one", "two"])


if __name__ == "__main__":
    unittest.main()
