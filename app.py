import sys

from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtGui import QIcon

from config import APP_ICON_PATH
from errors import StorageError
from database_files import (
    database_exists,
    database_filename,
    database_identifier,
    open_database,
)
from gui.database_picker import choose_database
from gui.main_window import MainWindow
from settings import load_settings, save_settings


def _reopen_last_database(settings):
    if not settings.reopen_last_database or not settings.last_database:
        return None
    name, filename = database_filename(settings.last_database)
    if not database_exists(filename):
        return None
    return open_database(name, filename)


def main():
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(APP_ICON_PATH))
    try:
        settings = load_settings()
        database = _reopen_last_database(settings)
        if database is None:
            database = choose_database()
    except (OSError, StorageError, ValueError) as error:
        QMessageBox.critical(None, "Could not open database", str(error))
        return 1
    if database is None:
        return 0

    settings.last_database = database_identifier(database)
    try:
        save_settings(settings)
    except (OSError, ValueError) as error:
        QMessageBox.warning(None, "Could not save settings", str(error))

    window = MainWindow(database, settings)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
