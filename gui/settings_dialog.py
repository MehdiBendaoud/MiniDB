from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QSpinBox,
)

from settings import AppSettings


class SettingsDialog(QDialog):
    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.setWindowTitle("MiniDB Settings")
        layout = QFormLayout(self)

        self.theme_input = QComboBox()
        self.theme_input.addItem("Light", "light")
        self.theme_input.addItem("Dark", "dark")
        self.theme_input.setCurrentIndex(
            self.theme_input.findData(settings.theme)
        )
        layout.addRow("Theme:", self.theme_input)

        self.font_size_input = QSpinBox()
        self.font_size_input.setRange(8, 24)
        self.font_size_input.setValue(settings.font_size)
        layout.addRow("Font size:", self.font_size_input)

        self.confirm_delete_input = QCheckBox()
        self.confirm_delete_input.setChecked(
            settings.confirm_before_delete_drop
        )
        layout.addRow(
            "Confirm before delete/drop:",
            self.confirm_delete_input,
        )

        self.autosave_input = QCheckBox()
        self.autosave_input.setChecked(settings.autosave)
        layout.addRow("Autosave changes:", self.autosave_input)

        self.reopen_database_input = QCheckBox()
        self.reopen_database_input.setChecked(settings.reopen_last_database)
        layout.addRow(
            "Reopen last database on start:",
            self.reopen_database_input,
        )

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def settings(self, current):
        return AppSettings(
            theme=self.theme_input.currentData(),
            font_size=self.font_size_input.value(),
            confirm_before_delete_drop=self.confirm_delete_input.isChecked(),
            autosave=self.autosave_input.isChecked(),
            reopen_last_database=self.reopen_database_input.isChecked(),
            last_database=current.last_database,
        )
