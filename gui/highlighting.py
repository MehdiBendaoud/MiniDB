from PySide6.QtCore import QRegularExpression, QStringListModel, Qt, Signal
from PySide6.QtGui import QColor, QFont, QSyntaxHighlighter, QTextCharFormat
from PySide6.QtWidgets import QCompleter, QPlainTextEdit


class CommandInput(QPlainTextEdit):
    commandSubmitted = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(40)
        self.setPlaceholderText("Type a MiniDB command...")
        self.setTabChangesFocus(True)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._command_history = []
        self._history_index = 0
        self._history_draft = ""
        self._suppress_completions = False

        self._completion_model = QStringListModel(self)
        self.completer = QCompleter(self._completion_model, self)
        self.completer.setWidget(self)
        self.completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.completer.setFilterMode(Qt.MatchFlag.MatchStartsWith)
        self.completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        self.completer.activated.connect(self.insert_completion)

    def text(self):
        return self.toPlainText()

    def setText(self, text):
        self.setPlainText(text)
        cursor = self.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.setTextCursor(cursor)

    def add_to_history(self, command):
        if command and (
            not self._command_history
            or self._command_history[-1] != command
        ):
            self._command_history.append(command)
        self._history_index = len(self._command_history)
        self._history_draft = ""

    def show_completions(self, candidates):
        if self._suppress_completions:
            self.completer.popup().hide()
            return
        text = self.text()
        cursor_position = self.textCursor().positionInBlock()
        before_cursor = text[:cursor_position]
        prefix = ""
        if before_cursor and not before_cursor[-1].isspace():
            prefix = before_cursor.rsplit(None, 1)[-1]
        if not prefix:
            self.completer.popup().hide()
            return

        self._completion_model.setStringList(
            sorted(set(candidates), key=str.casefold)
        )
        self.completer.setCompletionPrefix(prefix)
        if self.completer.completionCount():
            self.completer.complete(self.cursorRect())
        else:
            self.completer.popup().hide()

    def insert_completion(self, completion):
        cursor = self.textCursor()
        block = cursor.block()
        position = cursor.positionInBlock()
        block_text = block.text()
        was_at_end = position == len(block_text)
        before_cursor = block_text[:position]
        start = max(
            before_cursor.rfind(" "),
            before_cursor.rfind("\t"),
        ) + 1
        cursor.setPosition(block.position() + start)
        cursor.setPosition(
            block.position() + position,
            cursor.MoveMode.KeepAnchor,
        )
        cursor.insertText(completion)
        if was_at_end:
            cursor.insertText(" ")
        self.setTextCursor(cursor)
        self.setFocus()
        self.completer.popup().hide()

    def _navigate_history(self, offset):
        if not self._command_history:
            return
        if self._history_index == len(self._command_history):
            self._history_draft = self.text()
        self._history_index = min(
            max(self._history_index + offset, 0),
            len(self._command_history),
        )
        self._suppress_completions = True
        try:
            if self._history_index == len(self._command_history):
                self.setText(self._history_draft)
            else:
                self.setText(self._command_history[self._history_index])
        finally:
            self._suppress_completions = False
        cursor = self.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.setTextCursor(cursor)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape and self.completer.popup().isVisible():
            self.completer.popup().hide()
            event.accept()
            return
        if event.key() == Qt.Key.Key_Tab and self.completer.popup().isVisible():
            completion = self.completer.currentCompletion()
            if completion:
                self.insert_completion(completion)
            event.accept()
            return
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if self.completer.popup().isVisible():
                completion = self.completer.currentCompletion()
                if completion:
                    self.insert_completion(completion)
            else:
                self.commandSubmitted.emit()
            event.accept()
            return
        if event.key() in (Qt.Key.Key_Up, Qt.Key.Key_Down):
            if not self.completer.popup().isVisible():
                direction = -1 if event.key() == Qt.Key.Key_Up else 1
                self._navigate_history(direction)
                event.accept()
                return
        super().keyPressEvent(event)


class CommandHighlighter(QSyntaxHighlighter):
    _RULES = (
        (
            "command",
            r"\b(?:CREATE|ALTER|INSERT|UPDATE|SELECT|SORT|DELETE|"
            r"DROP|HELP|SAVE|LOAD|EXIT)\b",
        ),
        ("destructive", r"\b(?:DROP|DELETE)\b"),
        (
            "keyword",
            r"\b(?:WHERE|ROW|CELL|COLUMN|RANGE|KEY|ADD|ASC|DESC|TO|ALL)\b"
            r"|ORDER\s+BY",
        ),
        ("type", r"\b(?:int|str|float|bool)\b"),
        ("number", r"(?<![\w.])[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?(?![\w.])"),
        ("string", r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\''),
    )
    _COMMAND_PREFIX = "minidb> "

    def __init__(self, document, colors, command_lines_only=False):
        super().__init__(document)
        self.command_lines_only = command_lines_only
        self._compiled_rules = tuple(
            (
                format_name,
                QRegularExpression(
                    pattern,
                    QRegularExpression.PatternOption.CaseInsensitiveOption,
                ),
            )
            for format_name, pattern in self._RULES
        )
        self.set_colors(colors)

    def set_colors(self, colors):
        self.formats = {}
        for name, color in colors.items():
            text_format = QTextCharFormat()
            text_format.setForeground(QColor(color))
            if name == "destructive":
                text_format.setFontWeight(QFont.Weight.Bold)
            self.formats[name] = text_format
        self.rehighlight()

    def highlightBlock(self, text):
        offset = 0
        if self.command_lines_only:
            if not text.startswith(self._COMMAND_PREFIX):
                return
            offset = len(self._COMMAND_PREFIX)
            text = text[offset:]

        for format_name, expression in self._compiled_rules:
            match = expression.globalMatch(text)
            while match.hasNext():
                found = match.next()
                self.setFormat(
                    offset + found.capturedStart(),
                    found.capturedLength(),
                    self.formats[format_name],
                )
