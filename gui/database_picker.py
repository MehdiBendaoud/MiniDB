from PySide6.QtWidgets import QInputDialog, QMessageBox

from database_files import (
    create_database,
    database_exists,
    database_filename,
    list_database_files,
    open_database,
)


_CREATE_DATABASE_OPTION = "Create a new database..."


def choose_database(parent=None):
    choices = list_database_files() + [_CREATE_DATABASE_OPTION]
    selection, accepted = QInputDialog.getItem(
        parent,
        "Open a database",
        "Choose a database to work with:",
        choices,
        0,
        False,
    )
    if not accepted:
        return None

    if selection == _CREATE_DATABASE_OPTION:
        selection, accepted = QInputDialog.getText(
            parent,
            "Create a database",
            "Database name:",
        )
        if not accepted:
            return None
        name, filename = database_filename(selection)
        if database_exists(filename):
            raise ValueError(f"Database '{name}' already exists.")
        return create_database(name, filename)

    name, filename = database_filename(selection)
    return open_database(name, filename)


def switch_database(parent, selection, confirm_missing=True):
    name, filename = database_filename(selection)
    if database_exists(filename):
        return open_database(name, filename)
    if not confirm_missing:
        return None

    choice = QMessageBox.question(
        parent,
        "Create database?",
        f"Database '{name}' does not exist. Create it?",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.No,
    )
    if choice != QMessageBox.StandardButton.Yes:
        return None
    return create_database(name, filename)
