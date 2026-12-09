import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QCloseEvent
from PySide6.QtWidgets import QApplication, QMessageBox, QSplitter
from unittest.mock import patch

from database import Database
from gui.main_window import MainWindow
from gui.settings_dialog import SettingsDialog
from gui.themes import THEMES, build_stylesheet
from settings import AppSettings
from storage import load_database, save_database


class TestMainWindowLayout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.application = QApplication.instance() or QApplication([])

    def setUp(self):
        self.window = MainWindow(Database("minidb"))

    def tearDown(self):
        self.window._is_dirty = False
        self.window.close()

    def test_main_area_uses_resizable_horizontal_splitter(self):
        self.assertIsInstance(self.window.main_splitter, QSplitter)
        self.assertEqual(
            self.window.main_splitter.orientation(),
            Qt.Orientation.Horizontal,
        )
        self.assertEqual(self.window.main_splitter.count(), 2)

    def test_workspace_has_command_and_hidden_results_panels(self):
        workspace = self.window.main_splitter.widget(1)

        self.assertEqual(workspace.orientation(), Qt.Orientation.Vertical)
        self.assertEqual(workspace.count(), 2)
        self.assertTrue(self.window.results_panel.isHidden())
        self.assertTrue(self.window.command_input.isEnabled())

    def test_sidebar_has_database_tree_and_requested_controls(self):
        self.assertEqual(self.window.database_tree.topLevelItemCount(), 1)
        self.assertEqual(self.window.new_database_button.text(), "New database")
        self.assertEqual(self.window.new_table_button.text(), "New table")
        self.assertEqual(self.window.refresh_button.text(), "Refresh")
        self.assertEqual(self.window.settings_button.text(), "Settings")

    def test_scrollbar_styles_exist_for_both_themes(self):
        for theme, colors in THEMES.items():
            with self.subTest(theme=theme):
                stylesheet = build_stylesheet(colors)
                self.assertIn("QScrollBar:vertical", stylesheet)
                self.assertIn("QScrollBar:horizontal", stylesheet)
                self.assertIn(colors["border"], stylesheet)

    def test_undo_and_redo_actions_restore_gui_database_changes(self):
        self.window.command_input.setText("CREATE users id:int")
        self.window._submit_command()
        self.window.undo_action.trigger()
        self.assertFalse(self.window.database.table_exist("users"))
        self.window.redo_action.trigger()
        self.assertTrue(self.window.database.table_exist("users"))

    def test_double_click_edits_cell_and_refreshes_results(self):
        self.window.database.create_table(
            "users",
            [("id", int), ("full name", str)],
        )
        table = self.window.database.get_table("users")
        table.insert([1, "John Doe"])
        self.window.command_input.setText("SELECT users")
        self.window._submit_command()

        item = self.window.results_table.item(0, 2)
        with patch(
            "gui.main_window.QInputDialog.getText",
            return_value=("Mia Rose", True),
        ):
            self.window._edit_result_cell(item)

        self.assertEqual(table.rows, [[1, "Mia Rose"]])
        self.assertEqual(
            self.window.results_table.item(0, 2).text(),
            "Mia Rose",
        )
        self.assertTrue(self.window._is_dirty)

    def test_double_click_accepts_null_and_huge_integer(self):
        self.window.database.create_table(
            "measurements",
            [("id", int), ("note", str)],
        )
        table = self.window.database.get_table("measurements")
        table.insert([9223372036854775807, "original"])
        self.window.command_input.setText("SELECT measurements")
        self.window._submit_command()

        id_item = self.window.results_table.item(0, 1)
        with patch(
            "gui.main_window.QInputDialog.getText",
            return_value=("9223372036854775807", True),
        ):
            self.window._edit_result_cell(id_item)
        note_item = self.window.results_table.item(0, 2)
        with patch(
            "gui.main_window.QInputDialog.getText",
            return_value=("NULL", True),
        ):
            self.window._edit_result_cell(note_item)

        self.assertEqual(
            table.rows,
            [[9223372036854775807, None]],
        )

    def test_double_click_reuses_validation_and_handles_empty_results(self):
        self.window.database.create_table(
            "users",
            [("id", int)],
        )
        self.window.command_input.setText("SELECT users")
        self.window._submit_command()
        self.assertEqual(self.window.results_table.rowCount(), 0)

        table = self.window.database.get_table("users")
        table.insert([1])
        self.window.command_input.setText("SELECT users")
        self.window._submit_command()
        item = self.window.results_table.item(0, 1)
        with patch(
            "gui.main_window.QInputDialog.getText",
            return_value=("not-an-int", True),
        ):
            self.window._edit_result_cell(item)

        self.assertEqual(table.rows, [[1]])

    def test_command_input_height_tracks_large_font_setting(self):
        self.window.settings.font_size = 24
        self.window.set_theme("light")

        self.assertGreaterEqual(
            self.window.command_input.height(),
            self.window.command_input.fontMetrics().height() + 24,
        )

    def test_window_uses_the_desktop_database_icon(self):
        self.assertFalse(self.window.windowIcon().isNull())

    def test_command_input_runs_shared_commands_and_refreshes_tree(self):
        self.window.command_input.setText("CREATE users id:int name:str")
        self.window._submit_command()
        self.window.command_input.setText('INSERT users 1 "A, B"')
        self.window._submit_command()

        self.assertEqual(
            self.window.database.get_table("users").rows,
            [[1, "A, B"]],
        )
        table_item = self.window.database_tree.topLevelItem(0).child(0)
        self.assertEqual(table_item.text(0), "users")
        self.assertIn("table users created.", self.window.command_history.toPlainText())
        self.assertIn("row [1, 'A, B'] inserted", self.window.command_history.toPlainText())

    def test_multiline_input_is_not_run_as_one_command(self):
        command = "CREATE users id:int\nINSERT users 1"
        self.window.command_input.setText(command)

        self.window._submit_command()

        self.assertFalse(self.window.database.table_exist("users"))
        self.assertEqual(self.window.command_input.text(), command)
        self.assertIn(
            "Error: Enter one MiniDB command at a time.",
            self.window.command_history.toPlainText(),
        )

    def test_drop_command_uses_confirmation_dialog(self):
        self.window.database.create_table("users", [("id", int)])

        with patch(
            "gui.main_window.QMessageBox.question",
            return_value=QMessageBox.StandardButton.Yes,
        ) as question:
            self.window.command_input.setText("DROP users")
            self.window._submit_command()

        question.assert_called_once()
        self.assertFalse(self.window.database.table_exist("users"))

    def test_load_command_uses_confirmation_and_updates_database_status(self):
        loaded_database = Database("archive")
        loaded_database.create_table("events", [("id", int)])
        self.window.database.create_table("old_table", [("id", int)])

        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "archive.json")
            save_database(loaded_database, path)
            with patch(
                "gui.main_window.QMessageBox.question",
                return_value=QMessageBox.StandardButton.Yes,
            ) as question:
                self.window.command_input.setText(f'LOAD "{path}"')
                self.window._submit_command()

        question.assert_called_once()
        self.assertEqual(self.window.database.name, "archive")
        self.assertEqual(
            self.window.database_tree.topLevelItem(0).text(0),
            "archive",
        )
        self.assertEqual(
            self.window.statusBar().currentMessage(),
            "Database: archive | Tables: 1 | Rows: 0",
        )

    def test_exit_to_switches_database_in_the_window(self):
        replacement = Database("archive")

        with patch("gui.main_window.save_settings"):
            with patch(
                "gui.main_window.switch_database",
                return_value=replacement,
            ):
                self.window.command_input.setText("EXIT TO archive")
                self.window._submit_command()

        self.assertIs(self.window.database, replacement)
        self.assertEqual(
            self.window.database_tree.topLevelItem(0).text(0),
            "archive",
        )

    def test_select_renders_structured_results_and_sorts_only_the_view(self):
        self.window.database.create_table(
            "scores",
            [("id", int), ("score", float)],
            units={"score": "pts"},
        )
        table = self.window.database.get_table("scores")
        table.insert([2, 10.5])
        table.insert([10, 20.0])
        table.update_cell(2, "score", None)
        original_rows = [row[:] for row in table.rows]

        self.window.command_input.setText("SELECT scores ORDER BY id DESC")
        self.window._submit_command()

        self.assertFalse(self.window.results_panel.isHidden())
        self.assertEqual(self.window.results_table.rowCount(), 2)
        self.assertEqual(
            [
                self.window.results_table.horizontalHeaderItem(index).text()
                for index in range(self.window.results_table.columnCount())
            ],
            ["#", "A · id", "B · score (pts)"],
        )
        self.assertEqual(self.window.results_table.item(0, 0).text(), "2")
        self.assertEqual(self.window.results_table.item(0, 1).text(), "10")
        self.assertEqual(self.window.results_table.item(0, 2).text(), "NULL")
        self.assertEqual(
            self.window.results_table.item(0, 2).foreground().color(),
            QColor("#858b98"),
        )
        self.assertTrue(
            self.window.results_table.item(1, 2).textAlignment()
            & Qt.AlignmentFlag.AlignRight
        )
        self.assertNotIn("Table: scores", self.window.command_history.toPlainText())

        self.window.results_table.sortItems(
            1,
            Qt.SortOrder.AscendingOrder,
        )
        self.assertEqual(self.window.results_table.item(0, 1).text(), "2")
        self.assertEqual(table.rows, original_rows)

    def test_select_order_by_resets_a_previous_header_sort(self):
        self.window.database.create_table("scores", [("score", int)])
        table = self.window.database.get_table("scores")
        table.insert([1])
        table.insert([2])

        self.window.command_input.setText("SELECT scores ORDER BY score DESC")
        self.window._submit_command()
        self.window.results_table.sortItems(
            1,
            Qt.SortOrder.DescendingOrder,
        )

        self.window.command_input.setText("SELECT scores ORDER BY score ASC")
        self.window._submit_command()

        self.assertEqual(
            [
                self.window.results_table.item(row, 1).text()
                for row in range(self.window.results_table.rowCount())
            ],
            ["1", "2"],
        )

    def test_header_sort_keeps_null_values_last_in_both_directions(self):
        self.window.database.create_table("scores", [("score", int)])
        table = self.window.database.get_table("scores")
        table.insert([2])
        table.insert([None])
        table.insert([1])
        self.window.command_input.setText("SELECT scores")
        self.window._submit_command()

        header = self.window.results_table.horizontalHeader()
        header.setSortIndicator(1, Qt.SortOrder.AscendingOrder)
        self.window._sort_results_table(1)
        ascending = [
            self.window.results_table.item(row, 1).text()
            for row in range(self.window.results_table.rowCount())
        ]
        header.setSortIndicator(1, Qt.SortOrder.DescendingOrder)
        self.window._sort_results_table(1)
        descending = [
            self.window.results_table.item(row, 1).text()
            for row in range(self.window.results_table.rowCount())
        ]

        self.assertEqual(ascending, ["1", "2", "NULL"])
        self.assertEqual(descending, ["2", "1", "NULL"])
        self.assertEqual(table.rows, [[2], [None], [1]])

    def test_theme_change_preserves_non_null_result_foreground(self):
        self.window.database.create_table("scores", [("score", int)])
        table = self.window.database.get_table("scores")
        table.insert([1])
        table.insert([None])
        self.window.command_input.setText("SELECT scores")
        self.window._submit_command()

        self.window.set_theme("dark")

        values = {
            self.window.results_table.item(row, 1).text():
            self.window.results_table.item(row, 1).foreground().color()
            for row in range(self.window.results_table.rowCount())
        }
        null_color = QColor(self.window.theme_colors["null"])
        self.assertEqual(values["NULL"], null_color)
        self.assertNotEqual(values["1"], null_color)

    def test_header_sort_uses_accent_insensitive_order(self):
        self.window.database.create_table("names", [("name", str)])
        table = self.window.database.get_table("names")
        table.insert(["Émile"])
        table.insert(["zed"])
        self.window.command_input.setText("SELECT names")
        self.window._submit_command()

        self.window._sort_results_table(1)

        self.assertEqual(
            [
                self.window.results_table.item(row, 1).text()
                for row in range(self.window.results_table.rowCount())
            ],
            ["Émile", "zed"],
        )
        self.assertEqual(table.rows, [["Émile"], ["zed"]])

    def test_signed_64_bit_integer_renders_in_results(self):
        self.window.database.create_table("integers", [("value", int)])
        value = (2 ** 63) - 1
        self.window.database.get_table("integers").insert([value])

        self.window.command_input.setText("SELECT integers")
        self.window._submit_command()

        self.assertEqual(
            self.window.results_table.item(0, 1).text(),
            str(value),
        )

    def test_help_shows_text_results_and_can_be_closed(self):
        self.window.command_input.setText("HELP SELECT")
        self.window._submit_command()

        self.assertFalse(self.window.results_panel.isHidden())
        self.assertIn("SELECT -", self.window.results_text.toPlainText())
        self.window.close_results_button.click()
        self.assertTrue(self.window.results_panel.isHidden())

    def test_status_counts_and_dirty_marker_update_after_commands(self):
        self.window.command_input.setText("CREATE users id:int")
        self.window._submit_command()
        self.window.command_input.setText("INSERT users 1")
        self.window._submit_command()

        self.assertTrue(self.window.isWindowModified())
        self.assertEqual(
            self.window.statusBar().currentMessage(),
            "Database: minidb | Tables: 1 | Rows: 1 *",
        )

    def test_save_action_clears_dirty_marker_and_persists_database(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "minidb.json")
            save_database(self.window.database, path)
            self.window.database.path = path

            self.window.command_input.setText("CREATE users id:int")
            self.window._submit_command()
            self.window.save_action.trigger()

            self.assertFalse(self.window.isWindowModified())
            loaded = load_database(path)

        self.assertTrue(loaded.table_exist("users"))

    def test_save_as_updates_database_identity_and_last_database_setting(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch("commands.DATABASE_DIR", directory):
                with patch("gui.main_window.save_settings"):
                    self.window.command_input.setText("SAVE archive")
                    self.window._submit_command()

            self.assertEqual(self.window.database.name, "archive")
            self.assertEqual(
                self.window.database.path,
                os.path.join(directory, "archive.json"),
            )
            self.assertEqual(self.window.settings.last_database, "archive")

    def test_autosave_persists_database_after_mutation(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "minidb.json")
            database = Database("minidb")
            save_database(database, path)
            database.path = path
            self.window.close()
            self.window._is_dirty = False
            self.window = MainWindow(
                database,
                AppSettings(autosave=True),
            )

            self.window.command_input.setText("CREATE users id:int")
            self.window._submit_command()
            loaded = load_database(path)

        self.assertTrue(loaded.table_exist("users"))
        self.assertFalse(self.window.isWindowModified())

    def test_unsaved_changes_can_cancel_switch_or_be_discarded(self):
        self.window._is_dirty = True
        with patch(
            "gui.main_window.QMessageBox.exec",
            return_value=QMessageBox.StandardButton.Cancel,
        ):
            self.assertFalse(
                self.window._confirm_unsaved_changes("switching databases")
            )
        with patch(
            "gui.main_window.QMessageBox.exec",
            return_value=QMessageBox.StandardButton.Discard,
        ):
            self.assertTrue(
                self.window._confirm_unsaved_changes("switching databases")
            )

    def test_database_switch_resets_the_dirty_indicator(self):
        self.window.database.create_table("users", [("id", int)])
        self.window._update_dirty_state()
        self.assertTrue(self.window.isWindowModified())

        with patch("gui.main_window.save_settings"):
            self.window._activate_database(Database("archive"))

        self.assertFalse(self.window.isWindowModified())
        self.assertNotIn("*", self.window.statusBar().currentMessage())

    def test_database_tree_is_expanded_after_refresh(self):
        self.window.database.create_table("users", [("id", int)])
        self.window._refresh_database_tree()
        root = self.window.database_tree.topLevelItem(0)

        self.assertTrue(root.isExpanded())
        self.assertTrue(root.child(0).isExpanded())

    def test_tree_commands_quote_table_names_with_spaces(self):
        for operation, command in (
            ("SELECT", "SELECT 'my table'"),
            ("DROP", "DROP 'my table'"),
        ):
            with self.subTest(operation=operation):
                with patch.object(self.window, "_run_tree_command") as run:
                    self.window._run_tree_table_command(
                        operation,
                        "my table",
                    )

                run.assert_called_once_with(command)

    def test_exit_to_respects_unsaved_changes_cancel(self):
        self.window.database.create_table("users", [("id", int)])
        self.window._update_dirty_state()

        with patch(
            "gui.main_window.QMessageBox.exec",
            return_value=QMessageBox.StandardButton.Cancel,
        ):
            with patch("gui.main_window.switch_database") as switch:
                self.window.command_input.setText("EXIT TO archive")
                self.window._submit_command()

        switch.assert_not_called()
        self.assertEqual(self.window.database.name, "minidb")

    def test_close_event_can_be_cancelled_for_unsaved_changes(self):
        self.window._is_dirty = True
        event = QCloseEvent()

        with patch(
            "gui.main_window.QMessageBox.exec",
            return_value=QMessageBox.StandardButton.Cancel,
        ):
            self.window.closeEvent(event)

        self.assertFalse(event.isAccepted())

    def test_delete_uses_confirmation_setting(self):
        self.window.database.create_table("users", [("id", int)])
        self.window.database.get_table("users").insert([1])
        with patch(
            "gui.main_window.QMessageBox.question",
            return_value=QMessageBox.StandardButton.No,
        ) as question:
            self.window.command_input.setText("DELETE users ROW 1")
            self.window._submit_command()

        question.assert_called_once()
        self.assertEqual(self.window.database.get_table("users").rows, [[1]])

        self.window.settings.confirm_before_delete_drop = False
        with patch("gui.main_window.QMessageBox.question") as question:
            self.window.command_input.setText("DROP users")
            self.window._submit_command()
        question.assert_not_called()
        self.assertFalse(self.window.database.table_exist("users"))

    def test_new_table_button_uses_the_shared_create_command(self):
        with patch(
            "gui.main_window.QInputDialog.getText",
            return_value=("users id:int name:str", True),
        ):
            self.window.new_table_button.click()

        self.assertTrue(self.window.database.table_exist("users"))

    def test_new_database_button_creates_and_opens_database(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch("database_files.DATABASE_DIR", directory):
                with patch("gui.main_window.save_settings"):
                    with patch(
                        "gui.main_window.QInputDialog.getText",
                        return_value=("archive", True),
                    ):
                        self.window.new_database_button.click()

            self.assertEqual(self.window.database.name, "archive")
            self.assertTrue(
                os.path.isfile(os.path.join(directory, "archive.json"))
            )

    def test_settings_dialog_returns_updated_preferences(self):
        dialog = SettingsDialog(AppSettings())
        dialog.theme_input.setCurrentIndex(dialog.theme_input.findData("dark"))
        dialog.font_size_input.setValue(14)
        dialog.autosave_input.setChecked(True)

        settings = dialog.settings(AppSettings(last_database="archive"))

        self.assertEqual(settings.theme, "dark")
        self.assertEqual(settings.font_size, 14)
        self.assertTrue(settings.autosave)
        self.assertEqual(settings.last_database, "archive")


if __name__ == "__main__":
    unittest.main()
