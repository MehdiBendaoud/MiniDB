import unittest

from database import Database
from errors import TableExistsError, TableNotFoundError
from table import Table


class TestDatabase(unittest.TestCase):
    def setUp(self):
        self.db = Database("minidb")

    def test_initialization(self):
        self.assertEqual(self.db.name, "minidb")
        self.assertEqual(self.db.tables, {})

    def test_table_exist_false_for_unknown_table(self):
        self.assertFalse(self.db.table_exist("users"))

    def test_create_table(self):
        columns = [("id", int), ("name", str)]

        self.db.create_table("users", columns)

        table = self.db.tables["users"]
        self.assertIsInstance(table, Table)
        self.assertEqual(table.name, "users")
        self.assertEqual(table.columns, columns)
        self.assertEqual(table.rows, [])
        self.assertTrue(self.db.table_exist("users"))

    def test_create_table_rejects_empty_name(self):
        with self.assertRaisesRegex(ValueError, "non-empty"):
            self.db.create_table("", [("id", int)])

    def test_create_duplicate_table_raises(self):
        self.db.create_table("users", [("id", int)])

        with self.assertRaises(TableExistsError):
            self.db.create_table("users", [("name", str)])

    def test_get_existing_table(self):
        self.db.create_table("users", [("id", int)])

        table = self.db.get_table("users")

        self.assertIs(table, self.db.tables["users"])

    def test_get_unknown_table_raises(self):
        with self.assertRaises(TableNotFoundError):
            self.db.get_table("missing")

    def test_drop_existing_table(self):
        self.db.create_table("users", [("id", int)])

        self.db.drop_table("users")

        self.assertFalse(self.db.table_exist("users"))
        self.assertNotIn("users", self.db.tables)

    def test_drop_unknown_table_raises(self):
        with self.assertRaises(TableNotFoundError):
            self.db.drop_table("missing")

    def test_list_table_returns_table_names(self):
        self.db.create_table("users", [("id", int)])
        self.db.create_table("courses", [("code", str)])

        names = self.db.list_table()

        self.assertEqual(set(names), {"users", "courses"})
        self.assertIsInstance(names, list)

    def test_list_table_empty_database(self):
        self.assertEqual(self.db.list_table(), [])


class TestDatabaseHistory(unittest.TestCase):
    def setUp(self):
        self.db = Database("minidb")

    def test_undo_and_redo_restore_mutations(self):
        before = self.db.to_dict()
        self.db.create_table("users", [("id", int)])
        self.db.record_mutation(before)

        self.assertTrue(self.db.undo())
        self.assertFalse(self.db.table_exist("users"))
        self.assertTrue(self.db.redo())
        self.assertTrue(self.db.table_exist("users"))

    def test_history_is_limited_to_50_steps(self):
        for index in range(60):
            before = self.db.to_dict()
            self.db.create_table(f"t{index}", [("id", int)])
            self.db.record_mutation(before)

        for _ in range(50):
            self.assertTrue(self.db.undo())
        self.assertFalse(self.db.undo())
        self.assertEqual(len(self.db.tables), 10)

    def test_redo_history_is_cleared_by_new_mutation(self):
        before = self.db.to_dict()
        self.db.create_table("users", [("id", int)])
        self.db.record_mutation(before)
        self.db.undo()

        before = self.db.to_dict()
        self.db.create_table("courses", [("code", str)])
        self.db.record_mutation(before)

        self.assertFalse(self.db.redo())
        self.assertFalse(self.db.table_exist("users"))
        self.assertTrue(self.db.table_exist("courses"))


class TestDatabaseSerialization(unittest.TestCase):
    def setUp(self):
        self.db = Database("school")
        self.db.create_table("students", [("id", int), ("name", str)])
        self.db.tables["students"].insert([1, "Ali"])
        self.db.create_table("courses", [("code", str), ("credits", float)])
        self.db.tables["courses"].insert(["CS101", 4.5])

    def test_to_dict(self):
        data = self.db.to_dict()

        self.assertEqual(data["name"], "school")
        self.assertEqual(set(data["tables"]), {"students", "courses"})
        self.assertEqual(
            data["tables"]["students"],
            {"columns": [["id", "int"], ["name", "str"]],
             "rows": [[1, "Ali"]]}
        )

    def test_from_dict_restores_database(self):
        restored = Database.from_dict(self.db.to_dict())

        self.assertEqual(restored.name, "school")
        self.assertEqual(set(restored.tables), {"students", "courses"})
        self.assertEqual(
            restored.tables["students"].columns,
            [("id", int), ("name", str)]
        )
        self.assertEqual(
            restored.tables["students"].rows,
            [[1, "Ali"]]
        )

    def test_from_dict_rejects_integers_outside_signed_64_bit_range(self):
        data = {
            "name": "database",
            "tables": {
                "integers": {
                    "columns": [["value", "int"]],
                    "rows": [[2 ** 63]],
                }
            },
        }

        with self.assertRaisesRegex(ValueError, "signed 64-bit"):
            Database.from_dict(data)

    def test_empty_database_round_trip(self):
        empty = Database("empty")

        restored = Database.from_dict(empty.to_dict())

        self.assertEqual(restored.name, "empty")
        self.assertEqual(restored.tables, {})

    def test_round_trip_keeps_course_table_contents(self):
        restored = Database.from_dict(self.db.to_dict())
        course = restored.tables["courses"]

        self.assertEqual(course.columns, [("code", str), ("credits", float)])
        self.assertEqual(course.rows, [["CS101", 4.5]])

    def test_round_trip_returns_independent_table_rows(self):
        restored = Database.from_dict(self.db.to_dict())

        restored.tables["students"].insert([2, "Sara"])

        self.assertEqual(len(self.db.tables["students"].rows), 1)
        self.assertEqual(
            restored.tables["students"].rows,
            [[1, "Ali"], [2, "Sara"]]
        )

    def test_dropped_table_is_not_serialized(self):
        self.db.drop_table("courses")

        data = self.db.to_dict()

        self.assertNotIn("courses", data["tables"])
        self.assertIn("students", data["tables"])


if __name__ == "__main__":
    unittest.main()