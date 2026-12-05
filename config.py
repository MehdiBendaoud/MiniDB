import operator
from errors import ColumnError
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

DEFAULT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "minidb.json")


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
        ],
        "notes": [
            f"Available types: {', '.join(TYPES)}",
            "Units are display-only and can be added to int or float columns.",
        ],
    },
    "INSERT": {
        "info": "Add one or more rows to a table",
        "usage": ["INSERT <table> <value1> <value2> ... [, <value1> <value2> ...]"],
        "examples": ["INSERT students 1 Ali 20",
                     'INSERT students 2 "Mohamed Amine" 21',
                     "INSERT users john 25 1001 , mia 22 1002 , michal 24 1003"],
        "notes": ["Values go in column order; separate rows with commas.",
                  "Use quotes around text that contains spaces."],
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
        ],
        "notes": [
            "WHERE followed by column names displays those columns for every row.",
            "WHERE with an operator filters rows and displays all their columns.",
            "ORDER BY sorts displayed rows by column; ASC is the default and DESC reverses the order.",
            "Text sorts alphabetically without case sensitivity; NULL values appear last.",
            "Sorting only changes display order; row numbers still refer to the original table positions.",
            "Cell addresses use column letters and 1-based row numbers (for example, B2).",
            "Displayed tables show column letters, column names, and row numbers.",
            "CELL also accepts a row number and column name for compatibility.",
            "Operators: = != > < >= <=",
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
            "ASC is the default; text sorts alphabetically without case sensitivity.",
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
        "notes": [f"Default file: {DEFAULT_PATH}",
                "Overwrites the file with the current database; previous file is backed up as .bak.",
                "The .json extension is added if missing."],
    },
    "LOAD": {
        "info": "Load a database from a JSON file",
        "usage": ["LOAD", "LOAD <file>"],
        "examples": ["LOAD", "LOAD backup"],
        "notes": [f"Default file: {DEFAULT_PATH}",
                "Replaces the current database; unsaved changes are lost."],
    },
    "HELP": {
        "info": "Show this help",
        "usage": ["HELP", "HELP <command>"],
        "examples": ["HELP delete"],
    },
    "EXIT": {
        "info": "Leave the shell",
        "usage": ["EXIT"],
        "examples": ["EXIT"],
    },
}


# condition building methode to convert shell input condition into real condition to use as a command.
def build_condition(table, column, op, raw_value):
    if op not in OPERATORS:
        raise ValueError(f"Unknown operator '{op}'")
    
    for col_name, col_type in table.columns:
        if col_name == column:
            value = col_type(raw_value)
            compare = OPERATORS[op]
            return lambda row: (
                row[column] is not None and compare(row[column], value)
            )
    raise ColumnError(f"Column '{column}' does not exist.")


import re

def _compact(text):
    def collapse(match):
        return re.sub(r"\s*\n\s*", " ", match.group(0))
    return re.sub(r"\[[^\[\]{}]*\]", collapse, text)
