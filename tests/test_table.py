import unittest
from unittest.mock import patch

from table import Table
from errors import ColumnError, TypeMismatchError

class TestTable(unittest.TestCase):
    def setUp(self):
        self.columns = [
                        ("id", int),
                        ("name", str),
                        ("age", int)
                       ]
        
        self.table = Table("users", self.columns)
        
    def test_initialization(self):
        self.assertEqual(self.table.name, "users")
        self.assertEqual(self.table.columns, self.columns)
        self.assertEqual(self.table.rows, [])
      
        
    def test_insert_valid_row(self):
        self.table.insert([1, "Alice", 25])
        
        self.assertEqual(len(self.table.rows), 1)
        self.assertEqual(self.table.rows[0], [1, "Alice", 25])
        
    
    def test_insert_wrong_type(self):
        with self.assertRaises(TypeMismatchError):
            self.table.insert([1, "Alice", "twenty"])
            
    def test_insert_wrong_numbre_of_values(self):
        with self.assertRaises(ColumnError):
            self.table.insert([1, "Alice"])

    def test_initialization_rejects_duplicate_column_names(self):
        with self.assertRaisesRegex(ColumnError, "unique"):
            Table("users", [("name", str), ("name", int)])

    def test_insert_rejects_non_finite_float_values(self):
        table = Table("measurements", [("value", float)])

        for value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "finite"):
                    table.insert([value])

        table.insert([1.0])
        with self.assertRaisesRegex(ValueError, "finite"):
            table.update_cell(1, "value", float("nan"))
        self.assertEqual(table.rows, [[1.0]])

    def test_add_column_appends_null_values_to_existing_rows(self):
        self.table.insert([1, "Alice", 25])
        self.table.add_column("email", str)

        self.assertEqual(
            self.table.columns,
            [("id", int), ("name", str), ("age", int), ("email", str)],
        )
        self.assertEqual(self.table.rows, [[1, "Alice", 25, None]])

    def test_add_column_rejects_duplicate_name_without_changing_table(self):
        self.table.insert([1, "Alice", 25])

        with self.assertRaisesRegex(ColumnError, "already exists"):
            self.table.add_column("name", int)

        self.assertEqual(len(self.table.columns), 3)
        self.assertEqual(self.table.rows, [[1, "Alice", 25]])
            

class TestSelectAndAccess(unittest.TestCase):
    def setUp(self):
        self.table = Table(
            "users",
            [("id", int), ("name", str), ("salary", int)],
        )
        self.table.insert([1, "John", 2500])
        self.table.insert([2, "Jones", 3500])
        self.table.insert([3, "John", 4200])

    def test_select_filters_all_matching_rows(self):
        rows = self.table.select(
            condition=lambda row: row["name"].startswith("Jo")
        )

        self.assertEqual(
            rows,
            [[1, "John", 2500], [2, "Jones", 3500], [3, "John", 4200]],
        )

    def test_select_filters_and_projects_multiple_columns(self):
        rows = self.table.select(
            "name",
            "salary",
            condition=lambda row: row["salary"] > 3000,
        )

        self.assertEqual(rows, [["Jones", 3500], ["John", 4200]])

    def test_select_with_row_numbers_preserves_original_positions(self):
        rows, row_numbers = self.table.select_with_row_numbers(
            "name",
            condition=lambda row: row["salary"] > 3000,
        )

        self.assertEqual(rows, [["Jones"], ["John"]])
        self.assertEqual(row_numbers, [2, 3])

    def test_select_unknown_column_raises(self):
        with self.assertRaises(ColumnError):
            self.table.select("email")

    def test_get_row_uses_one_based_index_and_returns_copy(self):
        row = self.table.get_row(2)
        row[1] = "Changed"

        self.assertEqual(self.table.rows[1], [2, "Jones", 3500])
        with self.assertRaises(ValueError):
            self.table.get_row(0)

    def test_get_column_returns_values_and_rejects_unknown_column(self):
        self.assertEqual(self.table.get_column("name"), ["John", "Jones", "John"])
        with self.assertRaises(ColumnError):
            self.table.get_column("email")

    def test_get_cell_returns_value_at_row_and_column(self):
        self.assertEqual(self.table.get_cell(2, "salary"), 3500)
        with self.assertRaises(ColumnError):
            self.table.get_cell(2, "email")
        with self.assertRaises(ValueError):
            self.table.get_cell(4, "salary")

    def test_get_cell_by_spreadsheet_address(self):
        self.assertEqual(self.table.get_cell_by_address("C2"), 3500)
        self.assertEqual(self.table.get_cell_by_address("b3"), "John")

    def test_get_cell_by_spreadsheet_address_supports_columns_after_z(self):
        columns = [(f"column_{index}", int) for index in range(27)]
        table = Table("wide", columns)
        table.insert(list(range(27)))

        self.assertEqual(table.get_cell_by_address("AA1"), 26)

    def test_get_cell_by_spreadsheet_address_rejects_invalid_coordinates(self):
        with self.assertRaises(ValueError):
            self.table.get_cell_by_address("A0")
        with self.assertRaises(ValueError):
            self.table.get_cell_by_address("1A")
        with self.assertRaises(ColumnError):
            self.table.get_cell_by_address("D1")
        with self.assertRaises(ValueError):
            self.table.get_cell_by_address("A4")

    def test_display_shows_column_letters_names_and_row_numbers(self):
        with patch("builtins.print") as printed:
            self.table.display()

        output = "\n".join(str(call.args[0]) for call in printed.call_args_list)
        lines = output.splitlines()
        coordinate_line = lines[2]
        for label in ("A", "B", "C"):
            self.assertIn(label, coordinate_line)
        self.assertEqual(lines[3], lines[1])
        self.assertIn("| # |", output)
        self.assertIn("| 1 |", output)
        self.assertIn("| 3 |", output)

    
    
class TestDelete(unittest.TestCase):
    def setUp(self):
        self.table = Table("students", [("id", int), ("name", str), ("age", int)])
        self.table.insert([1, "Ali", 20])
        self.table.insert([2, "Sara", 22])
        self.table.insert([3, "Omar", 20])

    def test_delete_by_index_removes_correct_row(self):
        self.table.delete(index=1)
        self.assertEqual(len(self.table.rows), 2)
        self.assertEqual(self.table.rows[0], [2, "Sara", 22])

    def test_delete_by_index_returns_one(self):
        self.assertEqual(self.table.delete(index=2), 1)

    def test_delete_index_zero_raises(self):
        with self.assertRaises(ValueError):
            self.table.delete(index=0)

    def test_delete_index_too_large_raises(self):
        with self.assertRaises(ValueError):
            self.table.delete(index=99)

    def test_delete_by_condition_removes_matching_rows(self):
        count = self.table.delete(condition=lambda row: row["age"] == 20)
        self.assertEqual(count, 2)
        self.assertEqual(self.table.rows, [[2, "Sara", 22]])

    def test_delete_cell_sets_value_to_none(self):
        self.assertEqual(self.table.delete_cell_by_address("B2"), 1)
        self.assertEqual(self.table.rows[1], [2, None, 22])

    def test_delete_cell_by_row_and_column_sets_value_to_none(self):
        self.assertEqual(self.table.delete_cell(1, "age"), 1)
        self.assertEqual(self.table.rows[0], [1, "Ali", None])

    def test_display_renders_cleared_cells_as_null(self):
        self.table.delete_cell_by_address("B1")

        with patch("builtins.print") as printed:
            self.table.display()

        output = "\n".join(str(call.args[0]) for call in printed.call_args_list)
        self.assertIn("NULL", output)
        self.assertNotIn("None", output)

    def test_delete_multiple_columns_removes_schema_and_values(self):
        self.assertEqual(self.table.delete_columns("A", "age"), 2)
        self.assertEqual(self.table.columns, [("name", str)])
        self.assertEqual(
            self.table.rows,
            [["Ali"], ["Sara"], ["Omar"]],
        )

    def test_delete_column_removes_its_unit_metadata(self):
        table = Table(
            "payroll",
            [("salary", float), ("hours", int)],
            {"salary": "$", "hours": "h"},
        )

        table.delete_columns("salary")

        self.assertEqual(table.units, {"hours": "h"})

    def test_delete_columns_rejects_removing_every_column(self):
        with self.assertRaises(ValueError):
            self.table.delete_columns("A", "B", "C")
        self.assertEqual(len(self.table.columns), 3)

    def test_delete_columns_rejects_invalid_labels(self):
        with self.assertRaises(ColumnError):
            self.table.delete_columns("A1")

    def test_delete_condition_matching_nothing(self):
        count = self.table.delete(condition=lambda row: row["age"] > 100)
        self.assertEqual(count, 0)
        self.assertEqual(len(self.table.rows), 3)

    def test_delete_without_arguments_raises(self):
        with self.assertRaises(ValueError):
            self.table.delete()

    def test_delete_with_both_arguments_raises(self):
        with self.assertRaises(ValueError):
            self.table.delete(condition=lambda row: True, index=1)
        self.assertEqual(len(self.table.rows), 3)
        
        
class TestUpdate(unittest.TestCase):
    def setUp(self):
        self.table = Table(
            "users",
            [("id", int), ("name", str), ("score", float)],
        )
        self.table.insert([1, "John", 2.5])
        self.table.insert([2, "Mia", 3.5])

    def test_update_cell_by_address(self):
        self.assertEqual(self.table.update_cell_by_address("B1", "Mia"), 1)
        self.assertEqual(self.table.rows[0], [1, "Mia", 2.5])

    def test_update_row_rejects_bad_type_without_partial_changes(self):
        with self.assertRaises(TypeMismatchError):
            self.table.update_row(1, [9, "Ali", "not-a-float"])

        self.assertEqual(self.table.rows[0], [1, "John", 2.5])

    def test_update_column_by_letter(self):
        self.assertEqual(self.table.update_column("C", 4.0), 2)
        self.assertEqual(
            self.table.rows,
            [[1, "John", 4.0], [2, "Mia", 4.0]],
        )

    def test_update_range_applies_values_in_row_major_order(self):
        updated = self.table.update_range(
            "B1", "A2", [9, "Ali", 10, "Sara"]
        )

        self.assertEqual(updated, 4)
        self.assertEqual(
            self.table.rows,
            [[9, "Ali", 2.5], [10, "Sara", 3.5]],
        )


        
            
    
            
    
            
            
    
        
        
        
    
    