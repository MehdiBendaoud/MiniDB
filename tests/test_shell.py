import unittest
from unittest.mock import patch

from database import Database
from shell import run_shell


class TestShell(unittest.TestCase):
    def setUp(self):
        self.db = Database("minidb")

    def test_exit_stops_shell(self):
        with patch("builtins.input", side_effect=["EXIT"]):
            self.assertEqual(run_shell(self.db), ("choose", None))

    def test_exit_to_returns_target_database(self):
        with patch("builtins.input", side_effect=['EXIT TO "sales db"']):
            self.assertEqual(run_shell(self.db), ("switch", "sales db"))

    def test_exit_all_stops_the_program(self):
        with patch("builtins.input", side_effect=["EXIT ALL"]):
            self.assertEqual(run_shell(self.db), ("quit", None))

    def test_invalid_exit_syntax_is_reported(self):
        with patch("builtins.input", side_effect=["EXIT TO", "EXIT ALL"]):
            with patch("builtins.print") as printed:
                action = run_shell(self.db)

        self.assertEqual(action, ("quit", None))
        printed.assert_called_once_with("Error: Usage: EXIT [TO <db name>|ALL]")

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
            side_effect=["CREATE users id:int name:str", "EXIT"]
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
        with patch("builtins.input", side_effect=["create users id:int", "EXIT"]):
            run_shell(self.db)

        self.assertTrue(self.db.table_exist("users"))


if __name__ == "__main__":
    unittest.main()
