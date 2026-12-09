import math
import operator
import os

TYPES = {"int": int, "str": str, "float": float, "bool": bool}
TYPE_NAMES = {t: name for name, t in TYPES.items()}


OPERATORS = {
    "=": operator.eq,
    "!=": operator.ne,
    ">": operator.gt,
    "<": operator.lt,
    ">=": operator.ge,
    "<=": operator.le,
}

MIN_INTEGER_VALUE = -(2 ** 63)
MAX_INTEGER_VALUE = (2 ** 63) - 1

DATABASE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "databases")
APP_ICON_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "assets",
    "minidb.ico",
)
DEFAULT_PATH = os.path.join(DATABASE_DIR, "minidb.json")
LEGACY_DEFAULT_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "minidb.json"
)


HELP = {
    "CREATE": {
        "info": "Create a new table",
        "usage": [
            "CREATE <table> <column[(unit)]:type> "
            "[<column[(unit)]:type> ...]"
        ],
        "examples": [
            "CREATE students id:int name:str age:int",
            "CREATE payroll name:str salary($):float bonus(%):int",
            "CREATE users id:int PRIMARY KEY name:str UNIQUE",
        ],
        "notes": [
            f"Available types: {', '.join(TYPES)}",
            "Units are display-only and can be added to int or float columns.",
            "Boolean values accept true, false, 1, or 0, ignoring case.",
            "Integer values must fit in the signed 64-bit range.",
            "Float values must be finite; NaN and infinity are rejected.",
            "Append UNIQUE or PRIMARY KEY to a column definition.",
        ],
    },
    "ALTER": {
        "info": "Add a column to an existing table",
        "usage": [
            "ALTER <table> ADD COLUMN <column[(unit)]:type>",
            "ALTER <table> ADD COLUMN <column[(unit)]:type> UNIQUE",
            "ALTER <table> ADD COLUMN <column[(unit)]:type> PRIMARY KEY",
        ],
        "examples": [
            "ALTER students ADD COLUMN email:str",
            "ALTER payroll ADD COLUMN bonus(%):int",
        ],
        "notes": [
            "Existing rows receive NULL in the new column.",
            "Use UPDATE to fill the new column in existing rows.",
            "Column definitions use the same types and unit rules as CREATE.",
        ],
    },
    "INSERT": {
        "info": "Add one or more rows to a table",
        "usage": ["INSERT <table> <value1> <value2> ... [, <value1> <value2> ...]"],
        "examples": ["INSERT students 1 Ali 20",
                     'INSERT students 2 "Mohamed Amine" 21',
                     "INSERT users john 25 1001 , mia 22 1002 , michal 24 1003"],
        "notes": ["Values go in column order; separate rows with commas.",
                  "Use quotes around text that contains spaces.",
                  "Use NULL to insert a missing value in any column."],
    },
    "UPDATE": {
        "info": "Update cells, rows, columns, or ranges",
        "usage": [
            "UPDATE <table> CELL <address> <value>",
            "UPDATE <table> CELL <n> <column-name> <value>",
            "UPDATE <table> ROW <n> <value1> [<value2> ...]",
            "UPDATE <table> COLUMN <letter-or-name> <value>",
            "UPDATE <table> RANGE <start-cell>:<end-cell> <value> [...]",
        ],
        "examples": [
            "UPDATE users CELL B2 Mia",
            "UPDATE users CELL 2 name Mia",
            "UPDATE users ROW 2 2 Mia 31",
            "UPDATE users ROW 2 NULL",
            "UPDATE users COLUMN age 30",
            "UPDATE users RANGE B2:C3 NULL",
        ],
        "notes": [
            "Values are converted to their column types before they are stored.",
            "Boolean values accept true, false, 1, or 0, ignoring case.",
            "Float values must be finite; NaN and infinity are rejected.",
            "Use NULL to clear cells; one NULL clears an entire row.",
            "A single RANGE value fills the rectangle; otherwise provide one value per cell in row order.",
            "CELL also accepts a row number and column name.",
        ],
    },
    "SELECT": {
        "info": "Display a table, selected columns, rows, or cells",
        "usage": [
            "SELECT <table>",
            "SELECT <table> WHERE <column> [<column> ...]",
            "SELECT <table> WHERE <column> <op> <value>",
            "SELECT <table> ROW <n>",
            "SELECT <table> CELL <address>",
            "SELECT <table> CELL <n> <column>",
            "SELECT <table> ORDER BY <column> [ASC|DESC]",
        ],
        "examples": [
            "SELECT students",
            "SELECT users WHERE name salary",
            "SELECT users WHERE salary > 3000",
            "SELECT users ROW 2",
            "SELECT users CELL B2",
            "SELECT users CELL 2 salary",
            "SELECT payroll ORDER BY salary DESC",
            "SELECT sales COUNT(*)",
            "SELECT sales SUM(amount)",
            "SELECT sales AVG(amount)",
            "SELECT sales MIN(amount)",
            "SELECT sales MAX(amount)",
            "SELECT sales GROUP BY category",
            "SELECT sales COUNT(*) GROUP BY category",
        ],
        "notes": [
            "WHERE followed by column names displays those columns for every row.",
            "WHERE with an operator filters rows and displays all their columns.",
            "ORDER BY sorts displayed rows by column; ASC is the default and DESC reverses the order.",
            "Text sorts alphabetically without case or accent sensitivity; NULL values appear last.",
            "Sorting only changes display order; row numbers still refer to the original table positions.",
            "Cell addresses use column letters and 1-based row numbers (for example, B2).",
            "Displayed tables show column letters, column names, and row numbers.",
            "CELL also accepts a row number and column name for compatibility.",
            "Use = NULL or != NULL to test for missing or non-missing values.",
            "Operators: = != > < >= <=",
            "Aggregates ignore NULL values; COUNT(*) counts all rows.",
            "SUM and AVG require numeric columns; GROUP BY is used with aggregate expressions.",
        ],
    },
    "EXPORT": {
        "info": "Export a table to a CSV file",
        "usage": ["EXPORT <table> [file]"],
        "examples": [
            "EXPORT students",
            'EXPORT "sales archive" "sales export"',
        ],
        "notes": [
            "The first CSV row contains column names.",
            "NULL values are exported as empty cells.",
            "Without a file name, the table name is used in the databases folder.",
        ],
    },
    "IMPORT": {
        "info": "Import a CSV file into a table",
        "usage": ["IMPORT <file> [table]"],
        "examples": [
            "IMPORT students.csv",
            'IMPORT "new students.csv" "student archive"',
        ],
        "notes": [
            "The first row must contain column names.",
            "A new table's column types are detected from the CSV values.",
            "An existing table requires the CSV header to match its columns in order.",
            "Empty cells become NULL.",
        ],
    },
    "SORT": {
        "info": "Reorder a table's rows by a column",
        "usage": ["SORT <table> <column> [ASC|DESC]"],
        "examples": [
            "SORT payroll salary",
            "SORT payroll salary DESC",
            "SORT students name ASC",
        ],
        "notes": [
            "ASC is the default; text sorts alphabetically ignoring case and accents.",
            "Accented text sorts with its unaccented base letter.",
            "Numeric values sort numerically and NULL values appear last.",
            "This changes the table's row order in memory; use SAVE to keep it in a database file.",
            "Column can be identified by its name or spreadsheet letter.",
        ],
    },
    "DELETE": {
        "info": "Delete rows, columns, or cell contents",
        "usage": [
            "DELETE <table> ROW <n>",
            "DELETE <table> CELL <address>",
            "DELETE <table> CELL <n> <column-name>",
            "DELETE <table> COLUMN <letter-or-name> [<letter-or-name> ...]",
            "DELETE <table> WHERE <column> <op> <value>",
            "DELETE <table> KEY <column>:<value> [<column>:<value> ...]",
        ],
        "examples": [
            "DELETE students ROW 2",
            "DELETE students CELL B2",
            "DELETE students COLUMN B age",
            "DELETE students WHERE age > 20",
            "DELETE users KEY name:john id:1",
        ],
        "notes": [
            "Deleting a row removes it; deleting a column removes it from the table.",
            "Deleting a cell sets its value to NULL without removing its row or column.",
            "KEY deletes rows matching every supplied column:value pair.",
            "Operators: = != > < >= <=",
            "Put spaces around the operator.",
        ],
    },
    "DROP": {
        "info": "Delete a whole table (asks for confirmation)",
        "usage": ["DROP <table>"],
        "examples": ["DROP students"],
        "notes": ["Answer y to confirm or n to cancel."],
    },
    "SAVE": {
        "info": "Save the database to a JSON file",
        "usage": ["SAVE", "SAVE <file>"],
        "examples": ["SAVE", "SAVE backup"],
        "notes": [f"Default folder: {DATABASE_DIR}",
                "SAVE without a file name uses the current database file.",
                "SAVE <file> changes the current database's file and name.",
                "Overwriting a different file requires confirmation; the previous file is backed up as .bak.",
                "The .json extension is added if missing."],
    },
    "LOAD": {
        "info": "Load a database from a JSON file",
        "usage": ["LOAD", "LOAD <file>"],
        "examples": ["LOAD", "LOAD backup"],
        "notes": [f"Default folder: {DATABASE_DIR}",
                "LOAD without a file name uses the current database file.",
                "Replaces the current database; unsaved changes are lost."],
    },
    "UNDO": {
        "info": "Undo the previous database change",
        "usage": ["UNDO"],
        "examples": ["UNDO"],
        "notes": ["Keeps up to 50 undo steps."],
    },
    "REDO": {
        "info": "Redo an undone database change",
        "usage": ["REDO"],
        "examples": ["REDO"],
        "notes": ["Redo history is cleared by a new change."],
    },
    "HELP": {
        "info": "Show this help",
        "usage": ["HELP", "HELP <command>"],
        "examples": ["HELP delete"],
    },
    "EXIT": {
        "info": "Return to database selection, switch databases, or quit MiniDB",
        "usage": ["EXIT", "EXIT TO <db name>", "EXIT ALL"],
        "examples": ["EXIT", "EXIT TO archive", "EXIT ALL"],
        "notes": [
            "EXIT returns to the database chooser.",
            "EXIT TO opens an existing database or asks before creating it.",
            "EXIT ALL closes the program.",
        ],
    },
}


def convert_value(raw_value, column_type):
    if raw_value is None or (
        isinstance(raw_value, str) and raw_value.casefold() == "null"
    ):
        return None

    if column_type is bool:
        if isinstance(raw_value, bool):
            return raw_value
        value = str(raw_value).strip().casefold()
        if value in ("true", "1"):
            return True
        if value in ("false", "0"):
            return False
        raise ValueError("Expected true, false, 1, or 0 for a boolean value.")

    value = column_type(raw_value)
    if column_type is int and not MIN_INTEGER_VALUE <= value <= MAX_INTEGER_VALUE:
        raise ValueError("Integer values must fit in the signed 64-bit range.")
    if column_type is float and not math.isfinite(value):
        raise ValueError("Float values must be finite.")
    return value


# Build a typed condition from the values supplied to WHERE.
def build_condition(table, column, op, raw_value):
    if op not in OPERATORS:
        raise ValueError(f"Unknown operator '{op}'")
    
    column_index = table.get_column_index(column)
    column_name, col_type = table.columns[column_index]
    value = convert_value(raw_value, col_type)
    if value is None:
        if op == "=":
            return lambda row: row[column_name] is None
        if op == "!=":
            return lambda row: row[column_name] is not None
        raise ValueError("NULL can only be compared using = or !=.")
    compare = OPERATORS[op]
    return lambda row: (
        row[column_name] is not None and compare(row[column_name], value)
    )


import re

def _compact(text):
    def collapse(match):
        return re.sub(r"\s*\n\s*", " ", match.group(0))
    return re.sub(r"\[[^\[\]{}]*\]", collapse, text)
