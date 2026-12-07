import os
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtGui import QTextCharFormat
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from database import Database
from gui.main_window import MainWindow
from gui.themes import THEMES


class TestGuiHighlighting(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.application = QApplication.instance() or QApplication([])

    def setUp(self):
        self.window = MainWindow(Database("minidb"))

    def tearDown(self):
        self.window._is_dirty = False
        self.window.close()

    @staticmethod
    def _format_for(block, token):
        start = block.text().index(token)
        end = start + len(token)
        for item in block.layout().formats():
            if item.start <= start and item.start + item.length >= end:
                return QTextCharFormat(item.format)
        raise AssertionError(f"No syntax format found for {token!r}.")

    def test_input_highlights_commands_keywords_types_strings_and_numbers(self):
        self.window.command_input.setText(
            'DROP users WHERE amount:float = 42 "forty two"'
        )
        block = self.window.command_input.document().firstBlock()
        colors = THEMES["light"]

        self.assertEqual(
            self._format_for(block, "DROP").foreground().color().name(),
            colors["destructive"],
        )
        self.assertTrue(self._format_for(block, "DROP").font().bold())
        self.assertEqual(
            self._format_for(block, "WHERE").foreground().color().name(),
            colors["keyword"],
        )
        self.assertEqual(
            self._format_for(block, "float").foreground().color().name(),
            colors["type"],
        )
        self.assertEqual(
            self._format_for(block, '"forty two"').foreground().color().name(),
            colors["string"],
        )
        self.assertEqual(
            self._format_for(block, "42").foreground().color().name(),
            colors["number"],
        )

    def test_history_highlights_commands_and_theme_menu_switches_styles(self):
        self.window.command_input.setText("CREATE users id:int")
        QTest.keyClick(self.window.command_input, Qt.Key.Key_Return)

        history = self.window.command_history.document()
        command_position = history.toPlainText().index("minidb> CREATE")
        command_block = history.findBlock(command_position)
        self.assertEqual(
            self._format_for(command_block, "CREATE")
            .foreground()
            .color()
            .name(),
            THEMES["light"]["command"],
        )

        with patch("gui.main_window.save_settings"):
            self.window.theme_actions["dark"].trigger()
            self.assertEqual(self.window.theme, "dark")
            self.assertTrue(self.window.theme_actions["dark"].isChecked())
            self.assertIn(THEMES["dark"]["window"], self.window.styleSheet())
            self.window.command_input.setText("SELECT users")
            self.assertEqual(
                self._format_for(
                    self.window.command_input.document().firstBlock(),
                    "SELECT",
                )
                .foreground()
                .color()
                .name(),
                THEMES["dark"]["command"],
            )
            self.assertEqual(
                self._format_for(command_block, "CREATE")
                .foreground()
                .color()
                .name(),
                THEMES["dark"]["command"],
            )
            self.window.theme_actions["light"].trigger()
        self.assertEqual(self.window.theme, "light")

    def test_autocomplete_offers_commands_tables_and_columns(self):
        self.window.database.create_table(
            "users",
            [("id", int), ("name", str)],
        )

        self.window.command_input.setText("SEL")
        self.assertIn(
            "SELECT",
            self.window.command_input.completer.model().stringList(),
        )
        self.window.command_input.insert_completion("SELECT")
        self.assertEqual(self.window.command_input.text(), "SELECT ")

        self.window.command_input.setText("us")
        self.assertIn(
            "users",
            self.window.command_input.completer.model().stringList(),
        )
        self.window.command_input.setText("na")
        self.assertIn(
            "name",
            self.window.command_input.completer.model().stringList(),
        )

    def test_enter_runs_command_instead_of_accepting_visible_completion(self):
        self.window.database.create_table(
            "p",
            [("id", int), ("name", str)],
        )
        self.window.show()
        self.window.command_input.setText("INSERT p 1 Al")
        QApplication.processEvents()

        self.assertTrue(self.window.command_input.completer.popup().isVisible())
        QTest.keyClick(self.window.command_input, Qt.Key.Key_Return)

        self.assertEqual(
            self.window.database.get_table("p").rows,
            [[1, "Al"]],
        )

    def test_up_and_down_navigate_command_history_and_restore_draft(self):
        self.window.command_input.add_to_history("SELECT users")
        self.window.command_input.add_to_history("HELP SELECT")
        self.window.command_input.setText("unfinished")

        QTest.keyClick(self.window.command_input, Qt.Key.Key_Up)
        self.assertEqual(self.window.command_input.text(), "HELP SELECT")
        QTest.keyClick(self.window.command_input, Qt.Key.Key_Up)
        self.assertEqual(self.window.command_input.text(), "SELECT users")
        QTest.keyClick(self.window.command_input, Qt.Key.Key_Down)
        self.assertEqual(self.window.command_input.text(), "HELP SELECT")
        QTest.keyClick(self.window.command_input, Qt.Key.Key_Down)
        self.assertEqual(self.window.command_input.text(), "unfinished")


if __name__ == "__main__":
    unittest.main()
