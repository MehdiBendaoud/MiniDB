import os
import csv
import tempfile
import unittest
from unittest.mock import patch

from commands import (
    COMMANDS,
    cmd_alter,
    cmd_create,
    cmd_delete,
    cmd_drop,
    cmd_export,
    cmd_help,
    cmd_import,
    cmd_insert,
    cmd_load,
    cmd_save,
    cmd_select,
    cmd_sort,
    cmd_update,
)
from database import Database
from errors import ColumnError, TableExistsError, TableNotFoundError
from storage import load_database, save_database


class TestCommands(unittest.TestCase):
    def setUp(self):
        self.db = Database("minidb")

    def test_command_registry_contains_all_commands(self):
        self.assertEqual(
            set(COMMANDS),
            {
                "CREATE", "ALTER", "INSERT", "UPDATE", "SELECT",
                "SORT", "EXPORT", "IMPORT", "DELETE", "DROP",
                "HELP", "SAVE", "LOAD",
            }
        )

    def test_cmd_create_creates_table(self):
        cmd_create(self.db, ["users", "id:int", "name:str"])

        table = self.db.get_table("users")
        self.assertEqual(table.name, "users")
        self.assertEqual(table.columns, [("id", int), ("name", str)])

    def test_primary_key_and_unique_constraints_reject_duplicates_and_null_primary(self):
        cmd_create(
            self.db,
            ["users", "id:int", "PRIMARY", "KEY", "name:str", "UNIQUE"],
        )

        table = self.db.get_table("users")
        table.insert([1, "Ali"])
        with self.assertRaisesRegex(ValueError, "Duplicate value"):
            table.insert([1, "Ali"])
        with self.assertRaisesRegex(ValueError, "cannot be NULL"):
            table.insert([None, "Sara"])

        table.insert([2, None])
        with self.assertRaisesRegex(ValueError, "Duplicate value"):
            table.update_cell(2, "name", "Ali")

        self.assertEqual(table.rows, [[1, "Ali"], [2, None]])

    def test_primary_key_constraint_is_saved_in_json_and_old_format_loads(self):
        cmd_create(
            self.db,
            ["users", "id:int", "PRIMARY", "KEY", "name:str", "UNIQUE"],
        )
        table = self.db.get_table("users")
        table.insert([9223372036854775807, "Ali"])

        data = self.db.to_dict()
        self.assertEqual(
            data["tables"]["users"]["constraints"],
            {"id": "PRIMARY KEY", "name": "UNIQUE"},
        )
        restored = Database.from_dict(data)
        self.assertEqual(
            restored.get_table("users").rows,
            [[9223372036854775807, "Ali"]],
        )

        old_data = {
            "name": "old",
            "tables": {
                "users": {
                    "columns": [["id", "int"]],
                    "rows": [[1]],
                }
            },
        }
        old = Database.from_dict(old_data)
        self.assertFalse(old.get_table("users").constraints)

    def test_alter_supports_unique_and_primary_key_constraints(self):
        cmd_create(self.db, ["users", "id:int"])
        cmd_alter(
            self.db,
            ["users", "ADD", "COLUMN", "email:str", "UNIQUE"],
        )
        table = self.db.get_table("users")
        self.assertEqual(table.constraints, {"email": "UNIQUE"})

    def test_cmd_create_stores_numeric_column_units_as_display_metadata(self):
        cmd_create(
            self.db,
            ["payroll", "name:str", "salary($):float", "bonus(%):int"],
        )

        table = self.db.get_table("payroll")
        self.assertEqual(
            table.columns,
            [("name", str), ("salary", float), ("bonus", int)],
        )
        self.assertEqual(table.units, {"salary": "$", "bonus": "%"})

    def test_cmd_create_rejects_units_on_non_numeric_columns(self):
        with self.assertRaisesRegex(ValueError, "must use int or float"):
            cmd_create(self.db, ["users", "name($):str"])

    def test_cmd_create_rejects_malformed_unit_syntax(self):
        with self.assertRaises(ValueError):
            cmd_create(self.db, ["users", "salary($:float"])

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

    def test_cmd_create_rejects_duplicate_column_names(self):
        with self.assertRaisesRegex(ColumnError, "unique"):
            cmd_create(self.db, ["users", "name:str", "name:int"])

        self.assertFalse(self.db.table_exist("users"))

    def test_cmd_alter_adds_column_and_initializes_existing_rows_to_null(self):
        cmd_create(self.db, ["users", "id:int", "name:str"])
        table = self.db.get_table("users")
        table.insert([1, "Ali"])
        table.insert([2, "Sara"])

        with patch("builtins.print"):
            cmd_alter(self.db, ["users", "ADD", "COLUMN", "email:str"])

        self.assertEqual(
            table.columns,
            [("id", int), ("name", str), ("email", str)],
        )
        self.assertEqual(
            table.rows,
            [[1, "Ali", None], [2, "Sara", None]],
        )

        cmd_update(self.db, ["users", "CELL", "1", "email", "ali@example.com"])
        table.insert([3, "John", "john@example.com"])
        self.assertEqual(
            table.rows,
            [
                [1, "Ali", "ali@example.com"],
                [2, "Sara", None],
                [3, "John", "john@example.com"],
            ],
        )

    def test_cmd_alter_supports_numeric_units_and_rejects_duplicates(self):
        cmd_create(self.db, ["payroll", "name:str"])

        with patch("builtins.print"):
            cmd_alter(self.db, ["payroll", "ADD", "COLUMN", "bonus(%):int"])

        table = self.db.get_table("payroll")
        self.assertEqual(table.columns, [("name", str), ("bonus", int)])
        self.assertEqual(table.units, {"bonus": "%"})

        with self.assertRaises(ColumnError):
            cmd_alter(self.db, ["payroll", "ADD", "COLUMN", "bonus:int"])

        with self.assertRaisesRegex(ValueError, "Usage: ALTER"):
            cmd_alter(self.db, ["payroll", "COLUMN", "bonus:int"])

    def test_cmd_insert_converts_values_and_adds_row(self):
        cmd_create(self.db, ["users", "id:int", "name:str", "score:float"])

        cmd_insert(self.db, ["users", "1", "Alice", "9.5"])

        self.assertEqual(
            self.db.get_table("users").rows,
            [[1, "Alice", 9.5]]
        )

    def test_cmd_insert_treats_null_as_none_for_all_column_types(self):
        cmd_create(self.db, ["values", "id:int", "name:str", "enabled:bool"])

        cmd_insert(self.db, ["values", "NULL", "null", "NULL"])

        self.assertEqual(
            self.db.get_table("values").rows,
            [[None, None, None]],
        )
        self.db.get_table("values").insert([None, None, None])
        self.assertEqual(len(self.db.get_table("values").rows), 2)

    def test_null_conditions_match_null_and_non_null_values(self):
        cmd_create(self.db, ["values", "name:str"])
        cmd_insert(self.db, ["values", "NULL"])
        cmd_insert(self.db, ["values", "MiniDB"])

        with patch("builtins.print"):
            equal_null = cmd_select(
                self.db,
                ["values", "WHERE", "name", "=", "NULL"],
            )
            not_equal_null = cmd_select(
                self.db,
                ["values", "WHERE", "name", "!=", "NULL"],
            )

        self.assertEqual(equal_null.rows, ((None,),))
        self.assertEqual(equal_null.row_numbers, (1,))
        self.assertEqual(not_equal_null.rows, (("MiniDB",),))
        self.assertEqual(not_equal_null.row_numbers, (2,))

    def test_null_rejects_ordered_comparisons(self):
        cmd_create(self.db, ["values", "id:int"])

        with self.assertRaisesRegex(ValueError, "NULL can only"):
            cmd_select(
                self.db,
                ["values", "WHERE", "id", ">", "NULL"],
            )

    def test_column_letters_work_in_select_where_cell_and_delete(self):
        cmd_create(self.db, ["users", "id:int", "name:str"])
        table = self.db.get_table("users")
        table.insert([1, "Ali"])
        table.insert([2, "Sara"])

        with patch("builtins.print"):
            projection = cmd_select(self.db, ["users", "WHERE", "B"])
            condition = cmd_select(
                self.db,
                ["users", "WHERE", "B", "=", "Sara"],
            )
            cell = cmd_select(self.db, ["users", "CELL", "1", "B"])

        self.assertEqual(projection.columns[0].name, "name")
        self.assertEqual(projection.rows, (("Ali",), ("Sara",)))
        self.assertEqual(condition.rows, ((2, "Sara"),))
        self.assertEqual(cell.rows, (("Ali",),))

        cmd_delete(self.db, ["users", "CELL", "1", "B"])
        self.assertIsNone(table.rows[0][1])

    def test_cmd_insert_parses_boolean_values_explicitly(self):
        cmd_create(self.db, ["flags", "enabled:bool"])

        cmd_insert(self.db, ["flags", "False", ",", "1"])

        self.assertEqual(
            self.db.get_table("flags").rows,
            [[False], [True]],
        )

        with self.assertRaisesRegex(ValueError, "boolean"):
            cmd_insert(self.db, ["flags", "no"])

        self.assertEqual(
            self.db.get_table("flags").rows,
            [[False], [True]],
        )

    def test_cmd_insert_rejects_non_finite_float_values(self):
        cmd_create(self.db, ["measurements", "value:float"])

        for raw_value in ("nan", "inf", "-Infinity"):
            with self.subTest(raw_value=raw_value):
                with self.assertRaisesRegex(ValueError, "finite"):
                    cmd_insert(self.db, ["measurements", raw_value])

        self.assertEqual(self.db.get_table("measurements").rows, [])

    def test_cmd_insert_rejects_integers_outside_signed_64_bit_range(self):
        cmd_create(self.db, ["integers", "value:int"])
        minimum = -(2 ** 63)
        maximum = (2 ** 63) - 1
        cmd_insert(
            self.db,
            ["integers", str(minimum), ",", str(maximum)],
        )

        self.assertEqual(
            self.db.get_table("integers").rows,
            [[minimum], [maximum]],
        )
        with self.assertRaisesRegex(ValueError, "signed 64-bit"):
            cmd_insert(self.db, ["integers", str(maximum + 1)])

    def test_update_and_where_share_boolean_and_finite_float_conversion(self):
        cmd_create(self.db, ["flags", "enabled:bool", "score:float"])
        table = self.db.get_table("flags")
        table.insert([False, 1.5])
        table.insert([True, 2.5])

        cmd_update(self.db, ["flags", "CELL", "2", "enabled", "0"])
        self.assertEqual(table.rows, [[False, 1.5], [False, 2.5]])

        with patch.object(table, "display") as display:
            cmd_select(self.db, ["flags", "WHERE", "enabled", "=", "false"])

        display.assert_called_once_with(
            rows=[[False, 1.5], [False, 2.5]],
            row_numbers=[1, 2],
        )

        with self.assertRaises(ValueError):
            cmd_update(self.db, ["flags", "CELL", "1", "enabled", "maybe"])
        with self.assertRaises(ValueError):
            cmd_update(self.db, ["flags", "CELL", "1", "score", "nan"])
        with self.assertRaisesRegex(ValueError, "finite"):
            cmd_select(self.db, ["flags", "WHERE", "score", "=", "inf"])

        self.assertEqual(table.rows, [[False, 1.5], [False, 2.5]])

    def test_unit_suffix_is_displayed_but_not_added_to_stored_value(self):
        cmd_create(self.db, ["payroll", "salary($):float", "bonus(%):int"])
        table = self.db.get_table("payroll")
        cmd_insert(self.db, ["payroll", "3000", "40"])

        self.assertEqual(table.rows, [[3000.0, 40]])

        with patch("builtins.print") as printed:
            table.display()

        output = "\n".join(str(call.args[0]) for call in printed.call_args_list)
        self.assertIn("salary($)", output)
        self.assertIn("3000.0$", output)
        self.assertIn("bonus(%)", output)
        self.assertIn("40%", output)

    def test_unit_suffixed_values_remain_numeric_for_conditions(self):
        cmd_create(self.db, ["payroll", "salary($):float"])
        table = self.db.get_table("payroll")
        table.insert([2500.0])
        table.insert([3500.0])

        with patch.object(table, "display") as display:
            cmd_select(self.db, ["payroll", "WHERE", "salary", ">", "3000"])

        display.assert_called_once_with(
            rows=[[3500.0]],
            row_numbers=[2],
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

    def test_csv_export_quotes_names_and_null_values(self):
        cmd_create(
            self.db,
            ["sales archive", "customer name:str", "amount:int"],
        )
        table = self.db.get_table("sales archive")
        table.insert(["Smith, Alex", None])
        table.insert(["Mohamed Amine", 9223372036854775807])

        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "sales export.csv")
            result = cmd_export(
                self.db,
                ["sales archive", path],
            )
            self.assertEqual(result, os.path.abspath(path))
            with open(path, "r", encoding="utf-8", newline="") as csv_file:
                rows = list(csv.reader(csv_file))

        self.assertEqual(
            rows,
            [
                ["customer name", "amount"],
                ["Smith, Alex", ""],
                ["Mohamed Amine", "9223372036854775807"],
            ],
        )

    def test_csv_import_detects_types_nulls_and_names_with_spaces(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "student archive.csv")
            with open(path, "w", encoding="utf-8", newline="") as csv_file:
                writer = csv.writer(csv_file)
                writer.writerow(["id", "full name", "score"])
                writer.writerow(["1", "John, Doe", ""])
                writer.writerow(["2", "Mia Rose", "95.5"])

            count = cmd_import(
                self.db,
                [path, "student archive"],
            )

        table = self.db.get_table("student archive")
        self.assertEqual(count, 2)
        self.assertEqual(
            table.columns,
            [("id", int), ("full name", str), ("score", float)],
        )
        self.assertEqual(
            table.rows,
            [[1, "John, Doe", None], [2, "Mia Rose", 95.5]],
        )

    def test_csv_import_existing_table_preserves_schema_and_supports_empty_table(self):
        cmd_create(self.db, ["events", "id:int", "message:str"])
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "events.csv")
            with open(path, "w", encoding="utf-8", newline="") as csv_file:
                writer = csv.writer(csv_file)
                writer.writerow(["id", "message"])

            count = cmd_import(self.db, [path, "events"])

        self.assertEqual(count, 0)
        self.assertEqual(self.db.get_table("events").rows, [])

    def test_csv_import_existing_table_rejects_bad_header_and_row_count(self):
        cmd_create(self.db, ["users", "id:int", "name:str"])
        with tempfile.TemporaryDirectory() as directory:
            bad_header = os.path.join(directory, "bad_header.csv")
            with open(bad_header, "w", encoding="utf-8", newline="") as csv_file:
                csv.writer(csv_file).writerow(["name", "id"])
            with self.assertRaises(ValueError):
                cmd_import(self.db, [bad_header, "users"])

            bad_row = os.path.join(directory, "bad_row.csv")
            with open(bad_row, "w", encoding="utf-8", newline="") as csv_file:
                writer = csv.writer(csv_file)
                writer.writerow(["id", "name"])
                writer.writerow(["1"])
            with self.assertRaises(ValueError):
                cmd_import(self.db, [bad_row, "users"])

        self.assertEqual(self.db.get_table("users").rows, [])

    def test_csv_import_rejects_bad_type_and_huge_integer(self):
        cmd_create(self.db, ["users", "id:int", "name:str"])
        cmd_create(self.db, ["huge table", "id:int"])
        with tempfile.TemporaryDirectory() as directory:
            bad_type = os.path.join(directory, "bad_type.csv")
            with open(bad_type, "w", encoding="utf-8", newline="") as csv_file:
                writer = csv.writer(csv_file)
                writer.writerow(["id", "name"])
                writer.writerow(["not-an-id", "John"])
            with self.assertRaises(ValueError):
                cmd_import(self.db, [bad_type, "users"])

            huge = os.path.join(directory, "huge.csv")
            with open(huge, "w", encoding="utf-8", newline="") as csv_file:
                writer = csv.writer(csv_file)
                writer.writerow(["id"])
                writer.writerow(["9223372036854775808"])
            with self.assertRaises(ValueError):
                cmd_import(self.db, [huge, "huge table"])

    def test_csv_import_rejects_empty_or_duplicate_header(self):
        with tempfile.TemporaryDirectory() as directory:
            empty = os.path.join(directory, "empty.csv")
            open(empty, "w", encoding="utf-8").close()
            with self.assertRaises(ValueError):
                cmd_import(self.db, [empty])

            duplicate = os.path.join(directory, "duplicate.csv")
            with open(duplicate, "w", encoding="utf-8", newline="") as csv_file:
                writer = csv.writer(csv_file)
                writer.writerow(["id", "id"])
            with self.assertRaises(ValueError):
                cmd_import(self.db, [duplicate])

    def test_cmd_insert_wrong_value_count_raises(self):
        cmd_create(self.db, ["users", "id:int", "name:str"])

        with self.assertRaises(ColumnError):
            cmd_insert(self.db, ["users", "1"])

    def test_cmd_update_cell_converts_value_to_column_type(self):
        cmd_create(self.db, ["users", "id:int", "name:str"])
        cmd_insert(self.db, ["users", "1", "John"])

        cmd_update(self.db, ["users", "CELL", "A1", "7"])

        self.assertEqual(self.db.get_table("users").rows, [[7, "John"]])

    def test_cmd_update_cell_accepts_null(self):
        cmd_create(self.db, ["users", "id:int", "name:str"])
        cmd_insert(self.db, ["users", "1", "John"])

        cmd_update(self.db, ["users", "CELL", "B1", "NULL"])

        self.assertEqual(self.db.get_table("users").rows, [[1, None]])

    def test_cmd_update_cell_accepts_row_and_column_name(self):
        cmd_create(self.db, ["users", "id:int", "name:str"])
        cmd_insert(self.db, ["users", "1", "John"])

        cmd_update(self.db, ["users", "CELL", "1", "name", "Mia"])

        self.assertEqual(self.db.get_table("users").rows, [[1, "Mia"]])

    def test_cmd_update_row_replaces_all_values(self):
        cmd_create(self.db, ["users", "id:int", "name:str", "age:int"])
        cmd_insert(self.db, ["users", "1", "John", "30"])

        cmd_update(self.db, ["users", "ROW", "1", "2", "Mia", "31"])

        self.assertEqual(
            self.db.get_table("users").rows,
            [[2, "Mia", 31]],
        )

    def test_cmd_update_row_null_clears_the_entire_row(self):
        cmd_create(self.db, ["users", "id:int", "name:str"])
        cmd_insert(self.db, ["users", "1", "John"])

        cmd_update(self.db, ["users", "ROW", "1", "NULL"])

        self.assertEqual(self.db.get_table("users").rows, [[None, None]])

    def test_cmd_update_column_applies_one_typed_value_to_all_rows(self):
        cmd_create(self.db, ["users", "id:int", "name:str"])
        cmd_insert(self.db, ["users", "1", "John"])
        cmd_insert(self.db, ["users", "2", "Mia"])

        cmd_update(self.db, ["users", "COLUMN", "B", "Guest"])

        self.assertEqual(
            self.db.get_table("users").rows,
            [[1, "Guest"], [2, "Guest"]],
        )

    def test_cmd_update_range_fills_rectangle(self):
        cmd_create(self.db, ["users", "id:int", "name:str"])
        cmd_insert(self.db, ["users", "1", "John"])
        cmd_insert(self.db, ["users", "2", "Mia"])

        cmd_update(self.db, ["users", "RANGE", "A1:B2", "8"])

        self.assertEqual(
            self.db.get_table("users").rows,
            [[8, "8"], [8, "8"]],
        )

    def test_cmd_update_range_accepts_one_value_per_cell(self):
        cmd_create(self.db, ["users", "id:int", "name:str"])
        cmd_insert(self.db, ["users", "1", "John"])
        cmd_insert(self.db, ["users", "2", "Mia"])

        cmd_update(
            self.db,
            ["users", "RANGE", "A1:B2", "3", "Ali", "4", "Sara"],
        )

        self.assertEqual(
            self.db.get_table("users").rows,
            [[3, "Ali"], [4, "Sara"]],
        )

    def test_cmd_update_invalid_range_is_atomic(self):
        cmd_create(self.db, ["users", "id:int", "age:float"])
        cmd_insert(self.db, ["users", "1", "20.5"])

        with self.assertRaises(ValueError):
            cmd_update(self.db, ["users", "RANGE", "A1:B1", "7", "bad"])

        self.assertEqual(self.db.get_table("users").rows, [[1, 20.5]])

    def test_cmd_update_invalid_row_value_count_does_not_change_row(self):
        cmd_create(self.db, ["users", "id:int", "name:str"])
        cmd_insert(self.db, ["users", "1", "John"])

        with self.assertRaises(ValueError):
            cmd_update(self.db, ["users", "ROW", "1", "2"])

        self.assertEqual(self.db.get_table("users").rows, [[1, "John"]])

    def test_cmd_update_invalid_row_conversion_is_atomic(self):
        cmd_create(self.db, ["users", "id:int", "age:float"])
        cmd_insert(self.db, ["users", "1", "20.5"])

        with self.assertRaises(ValueError):
            cmd_update(self.db, ["users", "ROW", "1", "2", "not-a-number"])

        self.assertEqual(self.db.get_table("users").rows, [[1, 20.5]])


    def test_cmd_select_calls_table_display(self):
        cmd_create(self.db, ["users", "id:int"])

        with patch.object(
            self.db.get_table("users"), "display", return_value=None
        ) as display:
            cmd_select(self.db, ["users"])

        display.assert_called_once_with()

    def test_cmd_select_where_displays_every_matching_full_row(self):
        cmd_create(self.db, ["users", "id:int", "name:str", "salary:int"])
        table = self.db.get_table("users")
        table.insert([1, "Mia", 2500])
        table.insert([2, "John", 3500])
        table.insert([3, "John", 4200])

        with patch.object(table, "display") as display:
            cmd_select(self.db, ["users", "WHERE", "name", "=", "John"])

        display.assert_called_once_with(rows=[
            [2, "John", 3500],
            [3, "John", 4200],
        ], row_numbers=[2, 3])

    def test_cmd_select_where_with_no_matches_displays_no_rows(self):
        cmd_create(self.db, ["users", "id:int", "name:str"])
        table = self.db.get_table("users")
        table.insert([1, "John"])

        with patch("builtins.print") as printed:
            cmd_select(self.db, ["users", "WHERE", "name", "=", "Mia"])

        printed.assert_called_once_with("No rows found in table 'users'.")

    def test_cmd_select_where_column_list_displays_projection(self):
        cmd_create(self.db, ["users", "id:int", "name:str", "salary:int"])
        table = self.db.get_table("users")
        table.insert([1, "John", 2500])
        table.insert([2, "Mia", 3500])

        with patch.object(table, "display") as display:
            cmd_select(self.db, ["users", "WHERE", "name", "salary"])

        display.assert_called_once_with(
            rows=[["John", 2500], ["Mia", 3500]],
            columns=["name", "salary"],
            row_numbers=[1, 2],
        )

    def test_cmd_select_row_displays_requested_row(self):
        cmd_create(self.db, ["users", "id:int", "name:str"])
        table = self.db.get_table("users")
        table.insert([1, "John"])
        table.insert([2, "Mia"])

        with patch.object(table, "display") as display:
            cmd_select(self.db, ["users", "ROW", "2"])

        display.assert_called_once_with(
            rows=[[2, "Mia"]],
            row_numbers=[2],
        )

    def test_cmd_select_cell_displays_requested_value(self):
        cmd_create(self.db, ["users", "id:int", "name:str"])
        table = self.db.get_table("users")
        table.insert([1, "John"])
        table.insert([2, "Mia"])

        with patch.object(table, "display") as display:
            cmd_select(self.db, ["users", "CELL", "2", "name"])

        display.assert_called_once_with(
            rows=[["Mia"]],
            columns=["name"],
            row_numbers=[2],
        )

    def test_cmd_select_cell_accepts_spreadsheet_address(self):
        cmd_create(self.db, ["users", "id:int", "name:str"])
        table = self.db.get_table("users")
        table.insert([1, "John"])
        table.insert([2, "Mia"])

        with patch.object(table, "display") as display:
            cmd_select(self.db, ["users", "CELL", "B2"])

        display.assert_called_once_with(
            rows=[["Mia"]],
            columns=["name"],
            row_numbers=[2],
            column_indices=[1],
        )

    def test_cmd_select_order_by_sorts_numeric_values_and_keeps_original_rows(self):
        cmd_create(self.db, ["payroll", "name:str", "salary:int"])
        table = self.db.get_table("payroll")
        table.insert(["Zoe", 2500])
        table.insert(["alice", 3200])
        table.insert(["Alice", 2900])
        table.insert(["Mia", 2700])
        table.update_cell(4, "salary", None)

        with patch.object(table, "display") as display:
            cmd_select(self.db, ["payroll", "ORDER", "BY", "salary"])

        display.assert_called_once_with(
            rows=[
                ["Zoe", 2500],
                ["Alice", 2900],
                ["alice", 3200],
                ["Mia", None],
            ],
            row_numbers=[1, 3, 2, 4],
        )
        self.assertEqual(
            table.rows,
            [
                ["Zoe", 2500],
                ["alice", 3200],
                ["Alice", 2900],
                ["Mia", None],
            ],
        )

    def test_cmd_select_order_by_descending_and_case_insensitive_text(self):
        cmd_create(self.db, ["payroll", "name:str", "salary:int"])
        table = self.db.get_table("payroll")
        table.insert(["Zoe", 2500])
        table.insert(["alice", 3200])
        table.insert(["Alice", 2900])
        table.insert(["Mia", 2700])
        table.update_cell(4, "salary", None)

        with patch.object(table, "display") as display:
            cmd_select(self.db, ["payroll", "ORDER", "BY", "salary", "DESC"])

        display.assert_called_once_with(
            rows=[
                ["alice", 3200],
                ["Alice", 2900],
                ["Zoe", 2500],
                ["Mia", None],
            ],
            row_numbers=[2, 3, 1, 4],
        )

        with patch.object(table, "display") as display:
            cmd_select(self.db, ["payroll", "ORDER", "BY", "name"])

        display.assert_called_once_with(
            rows=[
                ["alice", 3200],
                ["Alice", 2900],
                ["Mia", None],
                ["Zoe", 2500],
            ],
            row_numbers=[2, 3, 4, 1],
        )

    def test_cmd_select_order_by_rejects_invalid_direction(self):
        cmd_create(self.db, ["payroll", "salary:int"])

        with self.assertRaisesRegex(ValueError, "Usage: SELECT"):
            cmd_select(
                self.db, ["payroll", "ORDER", "BY", "salary", "SIDEWAYS"]
            )

    def test_select_aggregates_ignore_null_and_support_huge_numbers(self):
        cmd_create(
            self.db,
            ["sales", "category name:str", "amount:int"],
        )
        table = self.db.get_table("sales")
        table.insert(["food", 9223372036854775807])
        table.insert(["food", None])
        table.insert(["books", 2])

        count = cmd_select(self.db, ["sales", "COUNT(*)"])
        self.assertEqual(count.rows, ((3,),))
        self.assertEqual(count.columns[0].name, "COUNT(*)")

        amount_count = cmd_select(self.db, ["sales", "COUNT(amount)"])
        self.assertEqual(amount_count.rows, ((2,),))

        total = cmd_select(self.db, ["sales", "SUM(amount)"])
        self.assertEqual(total.rows, ((9223372036854775809,),))

        average = cmd_select(self.db, ["sales", "AVG(amount)"])
        self.assertEqual(
            average.rows,
            ((4611686018427387904.5,),),
        )

        minimum = cmd_select(self.db, ["sales", "MIN(amount)"])
        maximum = cmd_select(self.db, ["sales", "MAX(amount)"])
        self.assertEqual(minimum.rows, ((2,),))
        self.assertEqual(maximum.rows, ((9223372036854775807,),))

    def test_select_group_by_returns_one_row_per_group_with_aggregates(self):
        cmd_create(
            self.db,
            ["sales", "category name:str", "amount:int"],
        )
        table = self.db.get_table("sales")
        table.insert(["food", 10])
        table.insert(["food", None])
        table.insert(["books", 5])

        result = cmd_select(
            self.db,
            ["sales", "COUNT(*)", "SUM(amount)", "GROUP", "BY",
             "category name"],
        )

        self.assertEqual(
            [column.name for column in result.columns],
            ["category name", "COUNT(*)", "SUM(amount)"],
        )
        self.assertEqual(
            result.rows,
            (("food", 2, 10), ("books", 1, 5)),
        )

    def test_select_aggregate_with_where_and_empty_table(self):
        cmd_create(self.db, ["sales", "category:str", "amount:int"])
        filtered = cmd_select(
            self.db,
            ["sales", "COUNT(*)", "WHERE", "category", "=", "food"],
        )
        self.assertEqual(filtered.rows, ((0,),))

        empty_sum = cmd_select(self.db, ["sales", "SUM(amount)"])
        empty_min = cmd_select(self.db, ["sales", "MIN(amount)"])
        self.assertEqual(empty_sum.rows, ((None,),))
        self.assertEqual(empty_min.rows, ((None,),))

    def test_select_aggregate_rejects_bad_column_and_bad_numeric_type(self):
        cmd_create(self.db, ["users", "name:str", "amount:int"])
        table = self.db.get_table("users")
        table.insert(["John", 10])

        with self.assertRaisesRegex(ColumnError, "does not exist"):
            cmd_select(self.db, ["users", "SUM(missing)"])
        with self.assertRaisesRegex(ValueError, "numeric"):
            cmd_select(self.db, ["users", "SUM(name)"])

    def test_cmd_select_wrong_argument_count_raises(self):
        with self.assertRaises(ValueError):
            cmd_select(self.db, [])

    def test_cmd_sort_reorders_original_rows_and_keeps_nulls_last(self):
        cmd_create(self.db, ["payroll", "name:str", "salary:int"])
        table = self.db.get_table("payroll")
        table.insert(["Zoe", 2500])
        table.insert(["Alice", 3200])
        table.insert(["Mia", 2700])
        table.update_cell(3, "salary", None)
        original_rows = table.rows

        with patch("builtins.print"):
            cmd_sort(self.db, ["payroll", "salary"])

        self.assertIs(table.rows, original_rows)
        self.assertEqual(
            table.rows,
            [["Zoe", 2500], ["Alice", 3200], ["Mia", None]],
        )

        with patch("builtins.print"):
            cmd_sort(self.db, ["payroll", "salary", "DESC"])

        self.assertEqual(
            table.rows,
            [["Alice", 3200], ["Zoe", 2500], ["Mia", None]],
        )

    def test_cmd_sort_reorders_text_column_alphabetically(self):
        cmd_create(self.db, ["users", "name:str", "age:int"])
        table = self.db.get_table("users")
        table.insert(["zoe", 25])
        table.insert(["alice", 30])
        table.insert(["Alice", 28])

        with patch("builtins.print"):
            cmd_sort(self.db, ["users", "name", "ASC"])

        self.assertEqual(
            table.rows,
            [["alice", 30], ["Alice", 28], ["zoe", 25]],
        )

    def test_cmd_sort_orders_accented_text_with_its_base_letter(self):
        cmd_create(self.db, ["names", "name:str"])
        table = self.db.get_table("names")
        for name in ("Zoe", "Émile", "Adam", "zed"):
            table.insert([name])

        with patch("builtins.print"):
            cmd_sort(self.db, ["names", "name"])

        self.assertEqual(
            table.rows,
            [["Adam"], ["Émile"], ["zed"], ["Zoe"]],
        )

    def test_cmd_sort_rejects_invalid_direction_without_mutating_rows(self):
        cmd_create(self.db, ["users", "name:str"])
        table = self.db.get_table("users")
        table.insert(["Zoe"])
        table.insert(["Alice"])

        with self.assertRaisesRegex(ValueError, "Usage: SORT"):
            cmd_sort(self.db, ["users", "name", "SIDEWAYS"])

        self.assertEqual(table.rows, [["Zoe"], ["Alice"]])

    def test_cmd_delete_by_row_removes_row(self):
        cmd_create(self.db, ["users", "id:int", "name:str"])
        cmd_insert(self.db, ["users", "1", "Ali"])
        cmd_insert(self.db, ["users", "2", "Sara"])

        cmd_delete(self.db, ["users", "ROW", "1"])

        self.assertEqual(
            self.db.get_table("users").rows,
            [[2, "Sara"]]
        )

    def test_delete_checks_row_existence_before_confirmation(self):
        cmd_create(self.db, ["users", "id:int"])
        self.db.get_table("users").insert([1])
        confirmation_prompts = []

        with self.assertRaisesRegex(ValueError, "Row 99 does not exist"):
            cmd_delete(
                self.db,
                ["users", "ROW", "99"],
                confirm=lambda prompt: confirmation_prompts.append(prompt),
            )

        self.assertEqual(confirmation_prompts, [])
        self.assertEqual(self.db.get_table("users").rows, [[1]])

    def test_cmd_delete_by_condition_removes_matching_rows(self):
        cmd_create(self.db, ["users", "id:int", "age:int"])
        cmd_insert(self.db, ["users", "1", "20"])
        cmd_insert(self.db, ["users", "2", "30"])

        cmd_delete(self.db, ["users", "WHERE", "age", ">=", "25"])

        self.assertEqual(
            self.db.get_table("users").rows,
            [[1, 20]]
        )

    def test_cmd_delete_cell_sets_value_to_null(self):
        cmd_create(self.db, ["users", "id:int", "name:str"])
        cmd_insert(self.db, ["users", "1", "John"])
        cmd_insert(self.db, ["users", "2", "Mia"])

        cmd_delete(self.db, ["users", "CELL", "B2"])

        self.assertEqual(
            self.db.get_table("users").rows,
            [[1, "John"], [2, None]],
        )

    def test_cmd_delete_multiple_columns(self):
        cmd_create(self.db, ["users", "id:int", "name:str", "age:int"])
        cmd_insert(self.db, ["users", "1", "John", "30"])

        cmd_delete(self.db, ["users", "COLUMN", "A", "name"])

        table = self.db.get_table("users")
        self.assertEqual(table.columns, [("age", int)])
        self.assertEqual(table.rows, [[30]])

    def test_cmd_delete_key_matches_all_column_value_pairs(self):
        cmd_create(self.db, ["users", "id:int", "name:str"])
        cmd_insert(self.db, ["users", "1", "John"])
        cmd_insert(self.db, ["users", "2", "John"])
        cmd_insert(self.db, ["users", "3", "Mia"])

        cmd_delete(self.db, ["users", "KEY", "name:John", "id:2"])

        self.assertEqual(
            self.db.get_table("users").rows,
            [[1, "John"], [3, "Mia"]],
        )

    def test_cmd_delete_condition_skips_null_values(self):
        cmd_create(self.db, ["users", "id:int"])
        table = self.db.get_table("users")
        table.insert([1])
        table.insert([10])
        table.delete_cell_by_address("A1")

        cmd_delete(self.db, ["users", "WHERE", "id", ">", "2"])

        self.assertEqual(table.rows, [[None]])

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

    def test_cmd_drop_confirmation_interrupt_cancels(self):
        cmd_create(self.db, ["users", "id:int"])

        for interruption in (EOFError, KeyboardInterrupt):
            with self.subTest(interruption=interruption):
                with patch("builtins.input", side_effect=interruption):
                    with patch("builtins.print"):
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

    def test_save_without_filename_uses_current_database_file(self):
        path = os.path.join(self.tmp.name, "current.json")
        self.db.path = path

        cmd_save(self.db, [])

        self.assertTrue(os.path.exists(path))

    def test_named_save_uses_database_folder(self):
        database_dir = os.path.join(self.tmp.name, "databases")
        os.makedirs(database_dir)

        with patch("commands.DATABASE_DIR", database_dir):
            cmd_save(self.db, ["backup"])

        self.assertTrue(os.path.isfile(os.path.join(database_dir, "backup.json")))
        self.assertEqual(self.db.name, "backup")
        self.assertEqual(
            self.db.path,
            os.path.join(database_dir, "backup.json"),
        )

    def test_named_save_cannot_overwrite_another_file_without_confirmation(self):
        current_path = os.path.join(self.tmp.name, "current.json")
        precious_path = os.path.join(self.tmp.name, "precious.json")
        self.db.name = "current"
        self.db.path = current_path
        save_database(self.db, current_path)

        precious = Database("precious")
        precious.create_table("protected", [("id", int)])
        precious.get_table("protected").insert([99])
        save_database(precious, precious_path)

        with patch("builtins.print"):
            result = cmd_save(
                self.db,
                [precious_path],
                confirm=lambda prompt: False,
            )

        self.assertFalse(result)
        self.assertEqual(self.db.name, "current")
        self.assertEqual(self.db.path, current_path)
        self.assertEqual(
            load_database(precious_path).get_table("protected").rows,
            [[99]],
        )

    def test_named_save_as_confirms_overwrite_and_renames_database(self):
        current_path = os.path.join(self.tmp.name, "current.json")
        precious_path = os.path.join(self.tmp.name, "precious.json")
        self.db.name = "current"
        self.db.path = current_path
        save_database(self.db, current_path)

        precious = Database("precious")
        precious.create_table("protected", [("id", int)])
        precious.get_table("protected").insert([99])
        save_database(precious, precious_path)

        with patch("builtins.print"):
            result = cmd_save(
                self.db,
                [precious_path],
                confirm=lambda prompt: True,
            )

        saved = load_database(precious_path)
        backup = load_database(precious_path + ".bak")
        self.assertTrue(result)
        self.assertEqual(self.db.name, "precious")
        self.assertEqual(self.db.path, precious_path)
        self.assertEqual(saved.name, "precious")
        self.assertEqual(saved.get_table("users").rows, [[1, "Ali"]])
        self.assertEqual(backup.get_table("protected").rows, [[99]])

    def test_load_without_filename_uses_current_database_file(self):
        path = os.path.join(self.tmp.name, "current.json")
        self.db.path = path
        cmd_save(self.db, [])
        self.db.tables.clear()

        with patch("builtins.input", return_value="y"):
            cmd_load(self.db, [])

        self.assertIn("users", self.db.tables)

    def test_load_confirmation_interrupt_preserves_unsaved_changes(self):
        path = os.path.join(self.tmp.name, "current.json")
        self.db.path = path
        cmd_save(self.db, [])
        self.db.create_table("unsaved", [("id", int)])

        for interruption in (EOFError, KeyboardInterrupt):
            with self.subTest(interruption=interruption):
                with patch("builtins.input", side_effect=interruption):
                    with patch("builtins.print"):
                        result = cmd_load(self.db, [])

                self.assertFalse(result)
                self.assertTrue(self.db.table_exist("unsaved"))

    def test_load_updates_current_database_file(self):
        source = os.path.join(self.tmp.name, "source.json")
        selected = os.path.join(self.tmp.name, "selected.json")
        self.db.path = source
        cmd_save(self.db, [selected])
        self.db.path = source

        with patch("builtins.input", return_value="y"):
            cmd_load(self.db, [selected])

        self.assertEqual(self.db.path, selected)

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

        self.assertEqual(self.db.name, "backup")
        self.assertEqual(
            self.db.tables["users"].rows,
            [[1, "Ali"]]
        )

    def test_cmd_load_cancelled_keeps_database(self):
        path = os.path.join(self.tmp.name, "backup.json")
        cmd_save(self.db, [path])

        with patch("builtins.input", return_value="n"):
            cmd_load(self.db, [path])

        self.assertEqual(self.db.name, "backup")
        self.assertIn("users", self.db.tables)

    def test_cmd_load_rejects_multiple_paths(self):
        with self.assertRaises(ValueError):
            cmd_load(self.db, ["one", "two"])


if __name__ == "__main__":
    unittest.main()
