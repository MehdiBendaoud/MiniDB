from copy import deepcopy
import shlex

from PySide6.QtCore import Qt
from PySide6.QtGui import (
    QAction,
    QColor,
    QIcon,
    QKeySequence,
    QTextCharFormat,
    QTextCursor,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QFrame,
    QHeaderView,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QMenu,
    QPushButton,
    QSplitter,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextBrowser,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from commands import COMMANDS
from config import APP_ICON_PATH
from database_files import (
    create_database,
    database_exists,
    database_filename,
    database_identifier,
    list_database_files,
)
from errors import StorageError
from gui.database_picker import choose_database, switch_database
from gui.highlighting import CommandHighlighter, CommandInput
from gui.settings_dialog import SettingsDialog
from gui.themes import THEMES, build_stylesheet
from shell import execute_line
from settings import AppSettings, save_settings
from table import TableDisplay, text_sort_key


class SortableTableWidgetItem(QTableWidgetItem):
    def __init__(self, text, sort_value):
        super().__init__(text)
        self.sort_value = sort_value

    def __lt__(self, other):
        value = self.sort_value
        other_value = other.sort_value
        if value is None:
            return False
        if other_value is None:
            return True
        if (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and isinstance(other_value, (int, float))
            and not isinstance(other_value, bool)
        ):
            return value < other_value
        return text_sort_key(str(value)) < text_sort_key(str(other_value))


class MainWindow(QMainWindow):
    def __init__(self, database, settings=None):
        super().__init__()
        self.database = database
        self.settings = settings or AppSettings()
        self._saved_snapshot = deepcopy(database.to_dict())
        self._is_dirty = False
        self.setWindowTitle("MiniDB - Database Manager[*]")
        self.setWindowIcon(QIcon(APP_ICON_PATH))
        self.resize(1180, 760)
        self.setMinimumSize(820, 560)
        self._build_layout()
        self.input_highlighter = CommandHighlighter(
            self.command_input.document(),
            THEMES["light"],
        )
        self.history_highlighter = CommandHighlighter(
            self.command_history.document(),
            THEMES[self.settings.theme],
            command_lines_only=True,
        )
        self.command_input.textChanged.connect(self._update_completions)
        self.command_input.cursorPositionChanged.connect(
            self._update_completions
        )
        self.theme_actions = {}
        self._build_theme_menu()
        self.set_theme(self.settings.theme)
        self._build_save_action()
        self.new_database_button.clicked.connect(self._new_database)
        self.new_table_button.clicked.connect(self._new_table)
        self.refresh_button.clicked.connect(self._refresh_database_tree)
        self.settings_button.clicked.connect(self._open_settings_dialog)
        self.database_tree.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )
        self.database_tree.customContextMenuRequested.connect(
            self._show_database_context_menu
        )
        self._refresh_database_tree()

    def _build_layout(self):
        self.main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.main_splitter.setObjectName("mainSplitter")
        self.main_splitter.setHandleWidth(6)
        self.main_splitter.addWidget(self._build_sidebar())
        self.main_splitter.addWidget(self._build_workspace())
        self.main_splitter.setStretchFactor(0, 1)
        self.main_splitter.setStretchFactor(1, 4)
        self.main_splitter.setSizes([260, 920])
        self.setCentralWidget(self.main_splitter)

    def _build_theme_menu(self):
        theme_menu = self.menuBar().addMenu("Theme")
        for theme, label in (("light", "Light"), ("dark", "Dark")):
            action = QAction(label, self)
            action.setCheckable(True)
            action.triggered.connect(
                lambda checked, selected_theme=theme: self.set_theme(
                    selected_theme,
                    persist=True,
                )
            )
            theme_menu.addAction(action)
            self.theme_actions[theme] = action

    def _build_save_action(self):
        self.save_action = QAction("Save", self)
        self.save_action.setShortcut(QKeySequence.StandardKey.Save)
        self.save_action.setShortcutContext(
            Qt.ShortcutContext.WindowShortcut
        )
        self.save_action.triggered.connect(
            lambda checked=False: self._save_current_database()
        )
        self.addAction(self.save_action)

        self.undo_action = QAction("Undo", self)
        self.undo_action.setShortcut(QKeySequence.StandardKey.Undo)
        self.undo_action.setShortcutContext(
            Qt.ShortcutContext.WindowShortcut
        )
        self.undo_action.triggered.connect(
            lambda checked=False: self._run_history_command("UNDO")
        )
        self.addAction(self.undo_action)

        self.redo_action = QAction("Redo", self)
        self.redo_action.setShortcut(QKeySequence.StandardKey.Redo)
        self.redo_action.setShortcutContext(
            Qt.ShortcutContext.WindowShortcut
        )
        self.redo_action.triggered.connect(
            lambda checked=False: self._run_history_command("REDO")
        )
        self.addAction(self.redo_action)

    def _run_history_command(self, command):
        self.command_input.setText(command)
        self._submit_command()

    def set_theme(self, theme, persist=False):
        if theme not in THEMES:
            raise ValueError(f"Unknown theme: {theme}")
        settings = deepcopy(self.settings)
        settings.theme = theme
        if persist and not self._persist_settings(settings):
            for name, action in self.theme_actions.items():
                action.setChecked(name == self.theme)
            return
        self.settings = settings
        self.theme = theme
        self.theme_colors = THEMES[theme]
        self.setStyleSheet(
            build_stylesheet(self.theme_colors, self.settings.font_size)
        )
        self.command_input.update_height()
        self.input_highlighter.set_colors(self.theme_colors)
        self.history_highlighter.set_colors(self.theme_colors)
        for name, action in self.theme_actions.items():
            action.setChecked(name == theme)
        for row in range(self.results_table.rowCount()):
            for column in range(1, self.results_table.columnCount()):
                item = self.results_table.item(row, column)
                if item is not None and item.sort_value is None:
                    item.setForeground(QColor(self.theme_colors["null"]))

    def _build_sidebar(self):
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(14, 16, 14, 14)
        layout.setSpacing(10)

        title = QLabel("MiniDB")
        title.setObjectName("appTitle")
        layout.addWidget(title)

        self.database_tree = QTreeWidget()
        self.database_tree.setObjectName("databaseTree")
        self.database_tree.setHeaderHidden(True)
        layout.addWidget(self.database_tree, 1)

        self.new_database_button = QPushButton("New database")
        self.new_database_button.setObjectName("newDatabaseButton")
        self.new_table_button = QPushButton("New table")
        self.new_table_button.setObjectName("newTableButton")
        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.setObjectName("refreshButton")
        self.settings_button = QPushButton("Settings")
        self.settings_button.setObjectName("settingsButton")
        for button in (
            self.new_database_button,
            self.new_table_button,
            self.refresh_button,
            self.settings_button,
        ):
            layout.addWidget(button)
        return sidebar

    def _build_workspace(self):
        self.workspace_splitter = QSplitter(Qt.Orientation.Vertical)
        self.workspace_splitter.setObjectName("workspaceSplitter")
        self.workspace_splitter.setHandleWidth(6)
        self.workspace_splitter.addWidget(self._build_command_panel())
        self.workspace_splitter.addWidget(self._build_results_panel())
        self.workspace_splitter.setStretchFactor(0, 4)
        self.workspace_splitter.setStretchFactor(1, 2)
        self.workspace_splitter.setSizes([600, 0])
        self.results_panel.hide()
        return self.workspace_splitter

    def _build_command_panel(self):
        panel = QFrame()
        panel.setObjectName("historyPanel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        heading = QLabel("Command history")
        heading.setStyleSheet("font-size: 12pt; font-weight: 600;")
        layout.addWidget(heading)

        self.command_history = QTextBrowser()
        self.command_history.setObjectName("commandHistory")
        self.command_history.setPlainText(
            "Welcome to MiniDB Desktop.\n"
            "Try commands such as CREATE, INSERT, SELECT, or HELP."
        )
        layout.addWidget(self.command_history, 1)

        command_row = QHBoxLayout()
        self.command_input = CommandInput()
        self.command_input.setObjectName("commandInput")
        self.command_input.commandSubmitted.connect(self._submit_command)
        command_row.addWidget(self.command_input, 1)

        self.run_button = QPushButton("Run")
        self.run_button.setObjectName("runCommandButton")
        self.run_button.clicked.connect(self._submit_command)
        command_row.addWidget(self.run_button)
        layout.addLayout(command_row)
        return panel

    def _build_results_panel(self):
        self.results_panel = QFrame()
        self.results_panel.setObjectName("resultsPanel")
        layout = QVBoxLayout(self.results_panel)
        layout.setContentsMargins(16, 12, 16, 12)

        header = QHBoxLayout()
        title = QLabel("Results")
        title.setStyleSheet("font-size: 12pt; font-weight: 600;")
        header.addWidget(title)
        header.addStretch(1)

        self.close_results_button = QPushButton("Close")
        self.close_results_button.setObjectName("closeResultsButton")
        self.close_results_button.clicked.connect(self.results_panel.hide)
        header.addWidget(self.close_results_button)
        layout.addLayout(header)

        self.results_summary = QLabel()
        layout.addWidget(self.results_summary)

        self.results_stack = QStackedWidget()
        self.results_stack.setObjectName("resultsStack")

        self.results_table = QTableWidget()
        self.results_table.setObjectName("resultsTable")
        self.results_table.setAlternatingRowColors(True)
        self.results_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.results_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.results_table.verticalHeader().setVisible(False)
        self.results_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        self.results_table.setSortingEnabled(False)
        self.results_table.horizontalHeader().setSortIndicatorShown(True)
        self.results_table.horizontalHeader().sectionClicked.connect(
            self._sort_results_table
        )
        self.results_table.itemDoubleClicked.connect(
            self._edit_result_cell
        )
        self.results_stack.addWidget(self.results_table)

        self.results_text = QTextBrowser()
        self.results_text.setObjectName("resultsText")
        self.results_stack.addWidget(self.results_text)
        layout.addWidget(self.results_stack, 1)
        return self.results_panel

    def _refresh_database_tree(self):
        self.database_tree.clear()
        root = QTreeWidgetItem([self.database.name])
        for table in self.database.tables.values():
            table_item = QTreeWidgetItem([table.name])
            for column_name, column_type in table.columns:
                unit = table.units.get(column_name)
                unit_text = f" ({unit})" if unit else ""
                column_item = QTreeWidgetItem(
                    [f"{column_name}{unit_text}: {column_type.__name__}"]
                )
                table_item.addChild(column_item)
            table_item.setExpanded(True)
            root.addChild(table_item)
        root.setExpanded(True)
        self.database_tree.addTopLevelItem(root)
        self.database_tree.expandAll()
        self._update_status_bar()

    def _update_status_bar(self):
        table_count = len(self.database.tables)
        row_count = sum(len(table.rows) for table in self.database.tables.values())
        dirty_mark = " *" if self._is_dirty else ""
        self.statusBar().showMessage(
            f"Database: {self.database.name} | "
            f"Tables: {table_count} | Rows: {row_count}{dirty_mark}"
        )

    def _update_dirty_state(self):
        self._is_dirty = self.database.to_dict() != self._saved_snapshot
        self.setWindowModified(self._is_dirty)
        self._update_status_bar()

    def _mark_saved(self):
        self._saved_snapshot = deepcopy(self.database.to_dict())
        self._update_dirty_state()

    def _activate_database(self, database):
        self.database = database
        self._saved_snapshot = deepcopy(database.to_dict())
        self._update_dirty_state()
        self._refresh_database_tree()
        self._remember_database_name()

    def _remember_database_name(self):
        settings = deepcopy(self.settings)
        settings.last_database = database_identifier(self.database)
        if self._persist_settings(settings):
            self.settings = settings

    def _persist_settings(self, settings=None):
        settings = settings or self.settings
        try:
            save_settings(settings)
        except (OSError, ValueError) as error:
            QMessageBox.warning(
                self,
                "Could not save settings",
                str(error),
            )
            return False
        return True

    def _open_settings_dialog(self):
        dialog = SettingsDialog(self.settings, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        settings = dialog.settings(self.settings)
        if not self._persist_settings(settings):
            return
        self.settings = settings
        self.set_theme(settings.theme)

    def _new_database(self):
        name_input, accepted = QInputDialog.getText(
            self,
            "New database",
            "Database name:",
        )
        if not accepted:
            return
        try:
            list_database_files()
            name, filename = database_filename(name_input)
            if database_exists(filename):
                raise ValueError(f"Database '{name}' already exists.")
        except (OSError, StorageError, ValueError) as error:
            QMessageBox.critical(self, "Could not create database", str(error))
            return
        if not self._confirm_unsaved_changes("switching databases"):
            return
        try:
            database = create_database(name, filename)
        except (OSError, StorageError, ValueError) as error:
            QMessageBox.critical(self, "Could not create database", str(error))
            return
        self._activate_database(database)

    def _new_table(self):
        definition, accepted = QInputDialog.getText(
            self,
            "New table",
            "Table name and columns (example: users id:int name:str):",
        )
        if not accepted:
            return
        self.command_input.setText(f"CREATE {definition}")
        self._submit_command()

    def _update_completions(self):
        candidates = set(COMMANDS)
        candidates.update(
            ("WHERE", "ROW", "CELL", "COLUMN", "RANGE", "KEY", "ORDER",
             "BY", "ASC", "DESC", "ADD", "TO", "ALL", "NULL", "UNDO",
             "REDO", "true", "false", "int", "str", "float", "bool",
             "EXPORT", "IMPORT")
        )
        for table in self.database.tables.values():
            candidates.add(table.name)
            candidates.update(name for name, _ in table.columns)
        self.command_input.show_completions(candidates)

    def _run_tree_command(self, command):
        self.command_input.setText(command)
        self._submit_command()

    def _run_tree_table_command(self, command, table_name):
        self._run_tree_command(f"{command} {shlex.quote(table_name)}")

    def _request_database_choice(self):
        if self._confirm_unsaved_changes("switching databases"):
            self._choose_database()

    def _show_database_context_menu(self, position):
        item = self.database_tree.itemAt(position)
        if item is None:
            return
        menu = QMenu(self)
        root = self.database_tree.topLevelItem(0)
        if item.parent() is None:
            open_action = menu.addAction("Open")
            open_action.triggered.connect(self._request_database_choice)
        else:
            table_item = item if item.parent() is root else item.parent()
            table_name = table_item.text(0)
            view_action = menu.addAction("View table")
            view_action.triggered.connect(
                lambda checked=False: self._run_tree_table_command(
                    "SELECT",
                    table_name,
                )
            )
            drop_action = menu.addAction("Drop table")
            drop_action.triggered.connect(
                lambda checked=False: self._run_tree_table_command(
                    "DROP",
                    table_name,
                )
            )
        menu.exec(self.database_tree.viewport().mapToGlobal(position))

    def _append_history(self, text, color):
        if not text:
            return
        cursor = self.command_history.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        if cursor.block().text():
            cursor.insertBlock()
        text_format = QTextCharFormat()
        text_format.setForeground(QColor(color))
        cursor.insertText(text.rstrip("\n"), text_format)
        cursor.insertBlock()
        self.command_history.setTextCursor(cursor)
        self.command_history.ensureCursorVisible()

    def _confirm_command(self, prompt):
        answer = QMessageBox.question(
            self,
            "Confirm database command",
            prompt.lstrip("> ").strip(),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        return answer == QMessageBox.StandardButton.Yes

    def _confirm_unsaved_changes(self, action):
        if not self._is_dirty:
            return True
        dialog = QMessageBox(self)
        dialog.setWindowTitle("Unsaved changes")
        dialog.setText(f"Save changes before {action}?")
        dialog.setIcon(QMessageBox.Icon.Warning)
        dialog.setStandardButtons(
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel
        )
        dialog.setDefaultButton(QMessageBox.StandardButton.Save)
        choice = dialog.exec()
        if choice == QMessageBox.StandardButton.Save:
            return self._save_current_database()
        return choice == QMessageBox.StandardButton.Discard

    def closeEvent(self, event):
        if self._confirm_unsaved_changes("closing MiniDB"):
            event.accept()
        else:
            event.ignore()

    def _save_current_database(self, manual=True):
        if manual:
            self.command_input.add_to_history("SAVE")
            self._append_history(
                "minidb> SAVE",
                self.theme_colors["command"],
            )
        result = execute_line(
            self.database,
            "SAVE",
            capture_output=True,
        )
        self._append_history(result.output, self.theme_colors["success"])
        if result.error is not None:
            message = result.error
            if result.prefix_error:
                message = f"Error: {message}"
            self._append_history(message, self.theme_colors["error"])
            return False
        self._mark_saved()
        return True

    def _show_results(self):
        self.results_panel.show()
        height = max(self.workspace_splitter.height(), 600)
        self.workspace_splitter.setSizes(
            [int(height * 0.65), int(height * 0.35)]
        )

    def _sort_results_table(self, column_index):
        header = self.results_table.horizontalHeader()
        order = header.sortIndicatorOrder()

        non_null_rows = []
        null_rows = []
        for row_index in range(self.results_table.rowCount()):
            row_items = [
                self.results_table.takeItem(row_index, item_column)
                for item_column in range(self.results_table.columnCount())
            ]
            sort_value = row_items[column_index].sort_value
            if sort_value is None:
                null_rows.append(row_items)
            else:
                non_null_rows.append((sort_value, row_items))

        def sort_key(entry):
            value = entry[0]
            return text_sort_key(value) if isinstance(value, str) else value

        non_null_rows.sort(
            key=sort_key,
            reverse=order == Qt.SortOrder.DescendingOrder,
        )
        sorted_rows = [
            row_items for _, row_items in non_null_rows
        ] + null_rows
        for row_index, row_items in enumerate(sorted_rows):
            for item_column, item in enumerate(row_items):
                self.results_table.setItem(row_index, item_column, item)

    def _show_table_results(self, result):
        self._result_table_name = result.table_name
        self._result_columns = tuple(result.columns)
        self.results_table.setSortingEnabled(False)
        self.results_table.setColumnCount(len(result.columns) + 1)
        self.results_table.setRowCount(len(result.rows))
        headers = ["#"]
        for column in result.columns:
            label = f"{column.label} · {column.name}"
            if column.unit:
                label += f" ({column.unit})"
            headers.append(label)
        self.results_table.setHorizontalHeaderLabels(headers)

        for row_index, (row_number, row) in enumerate(
            zip(result.row_numbers, result.rows)
        ):
            row_item = SortableTableWidgetItem(str(row_number), row_number)
            row_item.setTextAlignment(
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )
            self.results_table.setItem(row_index, 0, row_item)
            for column_index, value in enumerate(row, start=1):
                text = "NULL" if value is None else str(value)
                item = SortableTableWidgetItem(text, value)
                if value is None:
                    item.setForeground(QColor(self.theme_colors["null"]))
                elif isinstance(value, (int, float)) and not isinstance(
                    value, bool
                ):
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignRight
                        | Qt.AlignmentFlag.AlignVCenter
                    )
                self.results_table.setItem(row_index, column_index, item)

        if result.rows:
            self.results_summary.setText(f"{len(result.rows)} row(s)")
        else:
            self.results_summary.setText(
                f"No rows found in table '{result.table_name}'."
            )
        self.results_stack.setCurrentWidget(self.results_table)
        self.results_table.horizontalHeader().setSortIndicator(
            -1,
            Qt.SortOrder.AscendingOrder,
        )
        self._show_results()

    def _show_text_results(self, text):
        self.results_text.setPlainText(text)
        self.results_stack.setCurrentWidget(self.results_text)
        self.results_summary.clear()
        self._show_results()

    def _edit_result_cell(self, item):
        row = item.row()
        column = item.column()
        if column == 0:
            return
        if not hasattr(self, "_result_columns"):
            return

        row_item = self.results_table.item(row, 0)
        if row_item is None:
            return
        try:
            row_number = int(row_item.text())
        except ValueError:
            return

        column_data = self._result_columns[column - 1]
        current = "NULL" if item.sort_value is None else str(item.sort_value)
        value, accepted = QInputDialog.getText(
            self,
            "Edit cell",
            f"{column_data.name} (row {row_number}):",
            text=current,
        )
        if not accepted:
            return

        table_name = shlex.quote(self._result_table_name)
        column_name = shlex.quote(column_data.name)
        raw_value = shlex.quote(value.strip())
        line = f"UPDATE {table_name} CELL {row_number} {column_name} {raw_value}"
        self.command_input.add_to_history(line)
        self._append_history(
            f"minidb> {line}",
            self.theme_colors["command"],
        )
        result = execute_line(
            self.database,
            line,
            confirm=self._confirm_command,
            capture_output=True,
        )
        self._append_history(
            result.output,
            self.theme_colors["success"],
        )
        if result.error is not None:
            message = result.error
            if result.prefix_error:
                message = f"Error: {message}"
            self._append_history(message, self.theme_colors["error"])
            return

        last_command = getattr(self, "_last_select_command", None)
        if last_command:
            refresh = execute_line(
                self.database,
                last_command,
                confirm=self._confirm_command,
                capture_output=True,
            )
            if isinstance(refresh.data, TableDisplay):
                self._show_table_results(refresh.data)
            elif refresh.error is not None:
                self._append_history(
                    refresh.error,
                    self.theme_colors["error"],
                )
        self._refresh_database_tree()
        self._update_dirty_state()

    def _submit_command(self):
        raw_line = self.command_input.text()
        if "\n" in raw_line or "\r" in raw_line:
            self._append_history(
                "Error: Enter one MiniDB command at a time.",
                self.theme_colors["error"],
            )
            return
        line = raw_line.strip()
        self.command_input.clear()
        if not line:
            return

        self.command_input.add_to_history(line)
        command_name = line.split(maxsplit=1)[0].upper()
        if command_name == "SELECT":
            self._last_select_command = line
        self._append_history(f"minidb> {line}", self.theme_colors["command"])
        confirm = self._confirm_command
        if (
            command_name in ("DELETE", "DROP")
            and not self.settings.confirm_before_delete_drop
        ):
            confirm = lambda prompt: True
        result = execute_line(
            self.database,
            line,
            confirm=confirm,
            capture_output=True,
        )
        if isinstance(result.data, TableDisplay):
            self._show_table_results(result.data)
        elif isinstance(result.data, str):
            self._show_text_results(result.data)
        else:
            self.results_panel.hide()
            self._append_history(result.output, self.theme_colors["success"])

        if result.error is not None:
            message = result.error
            if result.prefix_error:
                message = f"Error: {message}"
            self._append_history(message, self.theme_colors["error"])

        if (
            result.command in ("LOAD", "SAVE")
            and result.data is True
            and result.error is None
        ):
            self._mark_saved()
            self._remember_database_name()
        else:
            self._update_dirty_state()
        if (
            result.error is None
            and self.settings.autosave
            and result.command not in ("LOAD", "SAVE")
            and self._is_dirty
        ):
            self._save_current_database(manual=False)

        if result.action == "choose":
            self._request_database_choice()
        elif result.action == "switch":
            if self._confirm_unsaved_changes("switching databases"):
                self._switch_database(result.target)
        elif result.action == "quit":
            self.close()
        else:
            self._refresh_database_tree()

    def _choose_database(self):
        try:
            database = choose_database(self)
        except (OSError, StorageError, ValueError) as error:
            QMessageBox.critical(self, "Could not open database", str(error))
            return
        if database is not None:
            self._activate_database(database)

    def _switch_database(self, name):
        try:
            database = switch_database(self, name)
        except (OSError, StorageError, ValueError) as error:
            QMessageBox.critical(self, "Could not switch database", str(error))
            return
        if database is not None:
            self._activate_database(database)
