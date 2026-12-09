THEMES = {
    "light": {
        "window": "#f4f6fa",
        "panel": "#ffffff",
        "input": "#ffffff",
        "text": "#20283a",
        "muted": "#8790a0",
        "border": "#dfe4ee",
        "splitter": "#e6eaf1",
        "button": "#edf1f8",
        "button_border": "#d5ddeb",
        "selection": "#dce6ff",
        "null": "#858b98",
        "success": "#21804a",
        "error": "#c0393b",
        "command": "#3157a4",
        "keyword": "#7c3aed",
        "type": "#b45309",
        "string": "#087443",
        "number": "#087f8c",
        "destructive": "#c0393b",
    },
    "dark": {
        "window": "#1b1f27",
        "panel": "#252b36",
        "input": "#171b22",
        "text": "#e5e9f0",
        "muted": "#9ba6b7",
        "border": "#3c4656",
        "splitter": "#343c49",
        "button": "#303949",
        "button_border": "#465367",
        "selection": "#394e75",
        "null": "#9ba6b7",
        "success": "#70cf91",
        "error": "#ff8585",
        "command": "#91adff",
        "keyword": "#d2a6ff",
        "type": "#ffc078",
        "string": "#8fdda9",
        "number": "#77d7e3",
        "destructive": "#ff8585",
    },
}


def build_stylesheet(colors, font_size=10):
    return f"""
        QMainWindow, QWidget {{
            background: {colors["window"]};
            color: {colors["text"]};
            font-family: "Segoe UI";
            font-size: {font_size}pt;
        }}
        QFrame#sidebar, QFrame#historyPanel, QFrame#resultsPanel {{
            background: {colors["panel"]};
            border: 1px solid {colors["border"]};
            border-radius: 8px;
        }}
        QLabel#appTitle {{
            color: {colors["command"]};
            font-size: 16pt;
            font-weight: 600;
        }}
        QPushButton {{
            background: {colors["button"]};
            border: 1px solid {colors["button_border"]};
            border-radius: 6px;
            padding: 8px 10px;
            text-align: left;
        }}
        QPushButton:disabled {{
            color: {colors["muted"]};
        }}
        QPlainTextEdit, QTextBrowser, QTreeWidget, QTableWidget {{
            background: {colors["input"]};
            color: {colors["text"]};
            border: 1px solid {colors["border"]};
            border-radius: 6px;
            padding: 8px;
        }}
        QTableWidget {{
            alternate-background-color: {colors["panel"]};
            gridline-color: {colors["border"]};
        }}
        QTableWidget::item:selected {{
            background: {colors["selection"]};
        }}
        QHeaderView::section {{
            background: {colors["button"]};
            color: {colors["text"]};
            border: 1px solid {colors["border"]};
            padding: 6px;
        }}
        QMenuBar, QMenu {{
            background: {colors["panel"]};
            color: {colors["text"]};
        }}
        QSplitter::handle {{
            background: {colors["splitter"]};
        }}
        QScrollBar:vertical {{
            background: {colors["panel"]};
            width: 12px;
            margin: 0px;
            border: none;
        }}
        QScrollBar::handle:vertical {{
            background: {colors["border"]};
            min-height: 24px;
            border-radius: 5px;
        }}
        QScrollBar::handle:vertical:hover {{
            background: {colors["muted"]};
        }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            height: 0px;
            background: transparent;
        }}
        QScrollBar:horizontal {{
            background: {colors["panel"]};
            height: 12px;
            margin: 0px;
            border: none;
        }}
        QScrollBar::handle:horizontal {{
            background: {colors["border"]};
            min-width: 24px;
            border-radius: 5px;
        }}
        QScrollBar::handle:horizontal:hover {{
            background: {colors["muted"]};
        }}
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
            width: 0px;
            background: transparent;
        }}
    """
