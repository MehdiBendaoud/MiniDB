import os
import tempfile
import os
import tempfile
import unittest
from unittest.mock import patch

from database import Database
from shell import execute_line, run_shell
from storage import load_database, save_database
from table import TableDisplay


class TestShell(unittest.TestCase):
    def setUp(self):
        self.db = Database("minidb")

    def test_exit_stops_shell(self):
        with patch("builtins.input", side_effect=["EXIT"]):
            self.assertEqual(run_shell(self.db), ("choose", None))

    def test_undo_redo_commands_restore_table_mutations(self):
        execute_line(self.db, "CREATE users id:int")
        execute_line(self.db, "INSERT users 9223372036854775807")

        undone = execute_line(self.db, "UNDO")
        self.assertTrue(undone.data)
        self.assertEqual(
            self.db.get_table("users").rows,
            [],
        )

        redone = execute_line(self.db, "REDO")
        self.assertTrue(redone.data)
        self.assertEqual(
            self.db.get_table("users").rows,
            [[9223372036854775807]],
        )

    def test_empty_undo_and_redo_report_no_change(self):
        undone = execute_line(self.db, "UNDO")
        redone = execute_line(self.db, "REDO")

        self.assertFalse(undone.data)
        self.assertFalse(redone.data)

    def test_new_mutation_clears_redo_history(self):
        execute_line(self.db, "CREATE users id:int")
        execute_line(self.db, "UNDO")
        execute_line(self.db, "CREATE courses code:str")

        redone = execute_line(self.db, "REDO")
        self.assertFalse(redone.data)

    def test_exit_to_returns_target_database(self):
        with patch("builtins.input", side_effect=['EXIT TO "sales db"']):
            self.assertEqual(run_shell(self.db), ("switch", "sales db"))

    def test_exit_all_stops_the_program(self):
        with patch("builtins.input", side_effect=["EXIT ALL"]):
            self.assertEqual(run_shell(self.db), ("quit", None))

    def test_exit_warns_about_unsaved_changes_and_can_be_cancelled(self):
        commands = [
            "CREATE users id:int",
            "EXIT",
            "c",
            "EXIT ALL",
            "n",
        ]
        with patch("builtins.input", side_effect=commands) as user_input:
            with patch("builtins.print"):
                result = run_shell(self.db)

        self.assertEqual(result, ("quit", None))
        prompts = [
            call.args[0]
            for call in user_input.call_args_list
            if call.args[0].startswith("Unsaved changes")
        ]
        self.assertEqual(len(prompts), 2)

    def test_exit_can_save_unsaved_changes_before_switching(self):
        with tempfile.TemporaryDirectory() as directory:
            self.db.path = os.path.join(directory, "minidb.json")
            with patch("builtins.input", side_effect=[
                "CREATE users id:int",
                "EXIT",
                "y",
            ]):
                with patch("builtins.print"):
                    result = run_shell(self.db)

            self.assertEqual(result, ("choose", None))
            self.assertTrue(load_database(self.db.path).table_exist("users"))

    def test_cancelled_switch_keeps_unsaved_snapshot_across_shell_restarts(self):
        commands = [
            "CREATE users id:int",
            "EXIT TO nothere",
            "n",
            "EXIT ALL",
            "n",
        ]
        with patch("builtins.input", side_effect=commands):
            with patch("builtins.print"):
                first = run_shell(self.db)
                second = run_shell(self.db)

        self.assertEqual(first, ("switch", "nothere"))
        self.assertEqual(second, ("quit", None))

    def test_invalid_exit_syntax_is_reported(self):
        with patch("builtins.input", side_effect=["EXIT TO", "EXIT ALL"]):
            with patch("builtins.print") as printed:
                action = run_shell(self.db)

        self.assertEqual(action, ("quit", None))
        printed.assert_called_once_with("Error: Usage: EXIT [TO <db name>|ALL]")

    def test_execute_line_uses_the_terminal_insert_parser(self):
        self.db.create_table("users", [("id", int), ("name", str)])

        result = execute_line(
            self.db,
            'INSERT users 1 "Smith, Alex", 2 Mia',
            capture_output=True,
        )

        self.assertIsNone(result.error)
        self.assertEqual(
            self.db.get_table("users").rows,
            [[1, "Smith, Alex"], [2, "Mia"]],
        )
        self.assertIn("inserted", result.output)

    def test_insert_preserves_backslashes_in_quoted_and_unquoted_values(self):
        self.db.create_table("paths", [("value", str)])

        result = execute_line(
            self.db,
            'INSERT paths C:\\Users\\mehdi, "C:\\Users\\zix"',
            capture_output=True,
        )

        self.assertIsNone(result.error)
        self.assertEqual(
            self.db.get_table("paths").rows,
            [[r"C:\Users\mehdi"], [r"C:\Users\zix"]],
        )

    def test_insert_preserves_backslashes_before_quote_or_comma(self):
        self.db.create_table("paths", [("value", str)])

        result = execute_line(
            self.db,
            'INSERT paths "C:\\", x',
            capture_output=True,
        )

        self.assertIsNone(result.error)
        self.assertEqual(
            self.db.get_table("paths").rows,
            [["C:\\"], ["x"]],
        )

        result = execute_line(
            self.db,
            "INSERT paths C:\\, y",
            capture_output=True,
        )

        self.assertIsNone(result.error)
        self.assertEqual(
            self.db.get_table("paths").rows,
            [["C:\\"], ["x"], ["C:\\"], ["y"]],
        )

    def test_execute_line_returns_command_errors_for_the_gui(self):
        result = execute_line(self.db, "SELECT missing", capture_output=True)

        self.assertEqual(result.error, "table not found.")
        self.assertTrue(result.prefix_error)
        self.assertEqual(result.command, "SELECT")

    def test_execute_line_returns_structured_select_data(self):
        self.db.create_table(
            "payroll",
            [("id", int), ("salary", float)],
            units={"salary": "$"},
        )
        table = self.db.get_table("payroll")
        table.insert([1, 120.5])
        table.insert([2, 200.0])

        result = execute_line(
            self.db,
            "SELECT payroll WHERE salary",
            capture_output=True,
        )

        self.assertIsInstance(result.data, TableDisplay)
        self.assertEqual(result.data.table_name, "payroll")
        self.assertEqual(result.data.columns[0].index, 1)
        self.assertEqual(result.data.columns[0].label, "B")
        self.assertEqual(result.data.columns[0].name, "salary")
        self.assertEqual(result.data.columns[0].column_type, float)
        self.assertEqual(result.data.columns[0].unit, "$")
        self.assertEqual(result.data.rows, ((120.5,), (200.0,)))
        self.assertEqual(result.data.row_numbers, (1, 2))
        self.assertIn("120.5$", result.output)

    def test_execute_line_returns_help_text_without_losing_terminal_output(self):
        result = execute_line(self.db, "HELP CREATE", capture_output=True)

        self.assertIsInstance(result.data, str)
        self.assertIn("CREATE -", result.data)
        self.assertEqual(result.output.strip(), result.data)

    def test_execute_line_uses_injected_confirmation(self):
        self.db.create_table("users", [("id", int)])

        result = execute_line(
            self.db,
            "DROP users",
            confirm=lambda prompt: True,
            capture_output=True,
        )

        self.assertFalse(self.db.table_exist("users"))
        self.assertIn("deleted", result.output)

    def test_execute_line_can_cancel_delete_with_injected_confirmation(self):
        self.db.create_table("users", [("id", int)])
        self.db.get_table("users").insert([1])

        result = execute_line(
            self.db,
            "DELETE users ROW 1",
            confirm=lambda prompt: False,
            capture_output=True,
        )

        self.assertEqual(self.db.get_table("users").rows, [[1]])
        self.assertIn("delete cancelled", result.output)
        self.assertEqual(result.command, "DELETE")

    def test_delete_missing_cell_or_column_is_rejected_before_confirmation(self):
        self.db.create_table("users", [("id", int), ("name", str)])

        for command in (
            "DELETE users CELL Z99",
            "DELETE users CELL 99 id",
            "DELETE users COLUMN missing",
        ):
            with self.subTest(command=command):
                confirmations = []
                result = execute_line(
                    self.db,
                    command,
                    confirm=lambda prompt: confirmations.append(prompt) or False,
                    capture_output=True,
                )
                self.assertIsNotNone(result.error)
                self.assertEqual(confirmations, [])

    def test_execute_line_passes_confirmation_to_named_save(self):
        self.db.create_table("users", [("id", int)])

        with tempfile.TemporaryDirectory() as directory:
            target = Database("archive")
            target.create_table("existing", [("id", int)])
            save_database(target, os.path.join(directory, "archive.json"))
            with patch("commands.DATABASE_DIR", directory):
                result = execute_line(
                    self.db,
                    "SAVE archive",
                    confirm=lambda prompt: False,
                    capture_output=True,
                )

        self.assertFalse(result.data)
        self.assertIn("save cancelled", result.output)
        self.assertFalse(self.db.path)

    def test_end_of_input_and_keyboard_interrupt_exit_cleanly(self):
        for interruption in (EOFError, KeyboardInterrupt):
            with self.subTest(interruption=interruption):
                with patch("builtins.input", side_effect=interruption):
                    with patch("builtins.print") as printed:
                        run_shell(self.db)

                printed.assert_called_once_with()

    def test_empty_input_is_ignored(self):
        with patch("builtins.input", side_effect=["", "EXIT"]):
            with patch("builtins.print") as printed:
                run_shell(self.db)

        printed.assert_not_called()

    def test_unknown_command_prints_error(self):
        with patch("builtins.input", side_effect=["UNKNOWN", "EXIT"]):
            with patch("builtins.print") as printed:
                run_shell(self.db)

        printed.assert_called_once_with("Unknown command: UNKNOWN")

    def test_create_command_dispatches_to_database(self):
        with patch(
            "builtins.input",
            side_effect=["CREATE users id:int name:str", "EXIT", "n"]
        ):
            run_shell(self.db)

        table = self.db.get_table("users")
        self.assertEqual(table.columns, [("id", int), ("name", str)])

    def test_alter_command_adds_a_column_through_shell(self):
        with patch(
            "builtins.input",
            side_effect=[
                "CREATE users id:int",
                "INSERT users 1",
                "ALTER users ADD COLUMN name:str",
                "EXIT",
                "n",
            ],
        ):
            run_shell(self.db)

        table = self.db.get_table("users")
        self.assertEqual(table.columns, [("id", int), ("name", str)])
        self.assertEqual(table.rows, [[1, None]])

    def test_create_and_insert_command_support_unit_suffixes(self):
        with patch(
            "builtins.input",
            side_effect=[
                "CREATE payroll name:str salary($):float bonus(%):int",
                'INSERT payroll "John Doe" 3000 40',
                "SELECT payroll",
                "EXIT",
                "n",
            ],
        ):
            with patch("builtins.print") as printed:
                run_shell(self.db)

        output = "\n".join(str(call.args[0]) for call in printed.call_args_list)
        self.assertIn("salary($)", output)
        self.assertIn("3000.0$", output)
        self.assertIn("40%", output)
        self.assertEqual(
            self.db.get_table("payroll").rows,
            [["John Doe", 3000.0, 40]],
        )

    def test_insert_command_accepts_comma_separated_rows(self):
        with patch(
            "builtins.input",
            side_effect=[
                "CREATE users name:str age:int id:int",
                'INSERT users "John, Doe" 25 1001, Mia 22 1002',
                "EXIT",
                "n",
            ],
        ):
            run_shell(self.db)

        self.assertEqual(
            self.db.get_table("users").rows,
            [["John, Doe", 25, 1001], ["Mia", 22, 1002]],
        )

    def test_insert_command_accepts_a_lone_comma_as_a_value(self):
        with patch(
            "builtins.input",
            side_effect=[
                "CREATE punctuation value:str",
                'INSERT punctuation ","',
                "EXIT",
                "n",
            ],
        ):
            run_shell(self.db)

        self.assertEqual(
            self.db.get_table("punctuation").rows,
            [[","]],
        )

    def test_select_command_displays_all_rows_matching_condition(self):
        with patch(
            "builtins.input",
            side_effect=[
                "CREATE users id:int name:str salary:int",
                "INSERT users 1 John 2500, 2 John 3500, 3 Mia 4200",
                "SELECT users WHERE name = John",
                "EXIT",
                "n",
            ],
        ):
            with patch("builtins.print") as printed:
                run_shell(self.db)

        output = "\n".join(
            str(call.args[0])
            for call in printed.call_args_list
            if str(call.args[0]).startswith("|")
        )
        self.assertIn("John", output)
        self.assertIn("2500", output)
        self.assertIn("3500", output)
        self.assertNotIn("Mia", output)
        self.assertEqual(
            self.db.get_table("users").rows,
            [[1, "John", 2500], [2, "John", 3500], [3, "Mia", 4200]],
        )

    def test_update_command_dispatches_through_shell(self):
        with patch(
            "builtins.input",
            side_effect=[
                "CREATE users id:int name:str",
                'INSERT users 1 "John Doe"',
                'UPDATE users CELL B1 "Mia Rose"',
                "EXIT",
                "n",
            ],
        ):
            run_shell(self.db)

        self.assertEqual(
            self.db.get_table("users").rows,
            [[1, "Mia Rose"]],
        )

    def test_command_error_is_printed(self):
        with patch("builtins.input", side_effect=["CREATE users", "EXIT"]):
            with patch("builtins.print") as printed:
                run_shell(self.db)

        printed.assert_called_once_with(
            "Error: Usage: CREATE <table> <column[(unit)]:type> "
            "[<column[(unit)]:type> ...]"
        )

    def test_commands_are_not_case_sensitive(self):
        with patch("builtins.input", side_effect=["create users id:int", "EXIT", "n"]):
            run_shell(self.db)

        self.assertTrue(self.db.table_exist("users"))


if __name__ == "__main__":
    unittest.main()
