import unittest
from unittest.mock import patch
from table import Table
from database import Database

import json
import os
import tempfile

from errors import StorageError
from storage import save_database, load_database


class TestTableSerialization(unittest.TestCase):
    def test_round_trip(self):
        original = Table("students", [("id", int), ("name", str)])
        original.insert([1, "Ali"])
        original.insert([2, "Sara"])

        restored = Table.from_dict("students", original.to_dict())

        self.assertEqual(restored.name, original.name)
        self.assertEqual(restored.columns, original.columns)
        self.assertEqual(restored.rows, original.rows)

    def test_round_trip_keeps_column_units(self):
        original = Table(
            "payroll",
            [("salary", float), ("bonus", int)],
            {"salary": "$", "bonus": "%"},
        )
        original.insert([3000.0, 40])

        restored = Table.from_dict("payroll", original.to_dict())

        self.assertEqual(restored.units, {"salary": "$", "bonus": "%"})
        self.assertEqual(restored.rows, [[3000.0, 40]])

    def test_loading_older_table_data_defaults_to_no_units(self):
        restored = Table.from_dict(
            "students",
            {
                "columns": [["id", "int"]],
                "rows": [[1]],
            },
        )

        self.assertEqual(restored.units, {})
        self.assertEqual(restored.rows, [[1]])

    def test_to_dict_uses_type_names(self):
        table = Table("students", [("id", int), ("name", str)])
        data = table.to_dict()
        self.assertEqual(data["columns"], [["id", "int"], ["name", "str"]])

    def test_empty_table_round_trip(self):
        original = Table("empty", [("id", int)])
        restored = Table.from_dict("empty", original.to_dict())
        self.assertEqual(restored.rows, [])
        self.assertEqual(restored.columns, [("id", int)])
        


class TestDatabaseSerialization(unittest.TestCase):
    def setUp(self):
        self.db = Database("minidb")
        students = Table("students", [("id", int), ("name", str), ("age", int)])
        students.insert([1, "Ali", 20])
        students.insert([2, "Sara", 22])
        courses = Table("courses", [("code", str), ("credits", float)])
        courses.insert(["CS101", 4.5])
        self.db.tables["students"] = students
        self.db.tables["courses"] = courses
        
        
    def test_round_trip_keeps_name_and_tables(self):
        restored = Database.from_dict(self.db.to_dict())
        self.assertEqual(restored.name, "minidb")
        self.assertEqual(set(restored.tables), {"students", "courses"})

    def test_round_trip_keeps_table_contents(self):
        restored = Database.from_dict(self.db.to_dict())
        for name, original in self.db.tables.items():
            self.assertEqual(restored.tables[name].columns, original.columns)
            self.assertEqual(restored.tables[name].rows, original.rows)

    def test_empty_database_round_trip(self):
        empty = Database("empty")
        restored = Database.from_dict(empty.to_dict())
        self.assertEqual(restored.name, "empty")
        self.assertEqual(restored.tables, {})

    def test_dropped_table_is_not_saved(self):
        del self.db.tables["courses"]
        data = self.db.to_dict()
        self.assertNotIn("courses", data["tables"])
        
    def test_restored_database_is_independent(self):
        restored = Database.from_dict(self.db.to_dict())
        restored.tables["students"].insert([3, "Omar", 21])
        self.assertEqual(len(self.db.tables["students"].rows), 2)
        
    
class TestSaveLoad(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "test.json")
        self.db = Database("minidb")
        students = Table("students", [("id", int), ("name", str)])
        students.insert([1, "Ali"])
        students.insert([2, "سارة"])
        self.db.tables["students"] = students

    def tearDown(self):
        self.tmp.cleanup()

    def test_save_then_load(self):
        save_database(self.db, self.path)
        loaded = load_database(self.path)
        self.assertEqual(loaded.name, "minidb")
        self.assertEqual(loaded.tables["students"].rows,
                         self.db.tables["students"].rows)
        self.assertEqual(loaded.tables["students"].columns,
                         self.db.tables["students"].columns)

    def test_save_load_preserves_sorted_row_order(self):
        from commands import cmd_sort

        with patch("builtins.print"):
            cmd_sort(self.db, ["students", "id", "DESC"])
        save_database(self.db, self.path)

        loaded = load_database(self.path)

        self.assertEqual(
            loaded.tables["students"].rows,
            [[2, "سارة"], [1, "Ali"]],
        )

    def test_save_load_preserves_added_column_and_values(self):
        from commands import cmd_alter, cmd_update

        with patch("builtins.print"):
            cmd_alter(self.db, ["students", "ADD", "COLUMN", "email:str"])
        cmd_update(self.db, ["students", "CELL", "1", "email", "ali@example.com"])
        save_database(self.db, self.path)

        loaded = load_database(self.path)

        self.assertEqual(
            loaded.tables["students"].columns,
            [("id", int), ("name", str), ("email", str)],
        )
        self.assertEqual(
            loaded.tables["students"].rows,
            [[1, "Ali", "ali@example.com"], [2, "سارة", None]],
        )

    def test_saving_after_reopening_keeps_previous_rows(self):
        save_database(self.db, self.path)
        reopened = load_database(self.path)
        reopened.tables["students"].insert([3, "Omar"])

        save_database(reopened, self.path)

        loaded = load_database(self.path)
        self.assertEqual(
            loaded.tables["students"].rows,
            [[1, "Ali"], [2, "سارة"], [3, "Omar"]],
        )

    def test_save_and_load_preserve_column_units(self):
        self.db.create_table("payroll", [("salary", float)], {"salary": "$"})
        self.db.get_table("payroll").insert([3000.0])

        save_database(self.db, self.path)
        loaded = load_database(self.path)

        self.assertEqual(loaded.get_table("payroll").units, {"salary": "$"})
        self.assertEqual(loaded.get_table("payroll").rows, [[3000.0]])

    def test_save_and_load_preserve_updated_values_and_nulls(self):
        from commands import cmd_update

        cmd_update(self.db, ["students", "CELL", "B1", "NULL"])
        cmd_update(self.db, ["students", "CELL", "A2", "3"])
        save_database(self.db, self.path)

        loaded = load_database(self.path)

        self.assertEqual(
            loaded.get_table("students").rows,
            [[1, None], [3, "سارة"]],
        )

    def test_load_missing_file_raises(self):
        with self.assertRaises(StorageError):
            load_database(os.path.join(self.tmp.name, "nope.json"))

    def test_load_broken_json_raises(self):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("{ this is not json")
        with self.assertRaises(StorageError):
            load_database(self.path)

    def test_load_unknown_type_raises(self):
        bad = {"name": "x", "tables": {"t": {"columns": [["a", "integer"]], "rows": []}}}
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(bad, f)
        with self.assertRaises(StorageError):
            load_database(self.path)

    def test_load_rejects_malformed_database_and_table_shapes(self):
        invalid_data = [
            {"name": "x", "tables": []},
            {
                "name": "x",
                "tables": {
                    "t": {"columns": [["age", "int"]], "rows": [["abc"]]}
                },
            },
            {
                "name": "x",
                "tables": {
                    "t": {"columns": [["age", "int"]], "rows": [[1, 2]]}
                },
            },
            {
                "name": "x",
                "tables": {
                    "t": {
                        "columns": [["age", "int"]],
                        "rows": "not-a-list",
                    }
                },
            },
            {
                "name": "x",
                "tables": {
                    "t": {
                        "columns": [["age", "int"], ["age", "int"]],
                        "rows": [[1, 2]],
                    }
                },
            },
        ]

        for data in invalid_data:
            with self.subTest(data=data):
                with open(self.path, "w", encoding="utf-8") as f:
                    json.dump(data, f)

                with self.assertRaises(StorageError):
                    load_database(self.path)

    def test_load_rejects_non_finite_float_values(self):
        bad = {
            "name": "x",
            "tables": {
                "measurements": {
                    "columns": [["value", "float"]],
                    "rows": [[float("nan")]],
                }
            },
        }
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(bad, f)

        with self.assertRaises(StorageError):
            load_database(self.path)

    def test_no_temp_file_left_behind(self):
        save_database(self.db, self.path)
        self.assertFalse(os.path.exists(self.path + ".tmp"))

    def test_failed_replace_removes_temporary_file(self):
        from unittest.mock import patch

        with open(self.path, "w", encoding="utf-8") as f:
            f.write("original")

        with patch("storage.os.replace", side_effect=OSError("replace failed")):
            with self.assertRaises(StorageError):
                save_database(self.db, self.path)

        self.assertFalse(os.path.exists(self.path + ".tmp"))
        with open(self.path, "r", encoding="utf-8") as f:
            self.assertEqual(f.read(), "original")
        

    def test_cmd_save_creates_loadable_file(self):
        from commands import cmd_save
        cmd_save(self.db, [self.path])
        loaded = load_database(self.path)
        self.assertEqual(loaded.tables["students"].rows,
                        self.db.tables["students"].rows)
        
    def test_cmd_load_replaces_contents(self):
        from unittest.mock import patch
        from commands import cmd_save, cmd_load
        cmd_save(self.db, [self.path])
        self.db.tables["students"].delete(index=1)
        with patch("builtins.input", return_value="y"):
            cmd_load(self.db, [self.path])
        self.assertEqual(len(self.db.tables["students"].rows), 2)

    def test_cmd_load_missing_file_keeps_db(self):
        from commands import cmd_load
        missing = os.path.join(self.tmp.name, "nope.json")
        with self.assertRaises(StorageError):
            cmd_load(self.db, [missing])
        self.assertEqual(len(self.db.tables["students"].rows), 2)
        
    


if __name__ == "__main__":
    unittest.main()