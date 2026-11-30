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
    "SELECT": {
        "info": "Display a table, selected columns, rows, or cells",
        "usage": [
            "SELECT <table>",
            "SELECT <table> WHERE <column> [<column> ...]",
            "SELECT <table> WHERE <column> <op> <value>",
            "SELECT <table> ROW <n>",
            "SELECT <table> CELL <n> <column>",
        ],
        "examples": [
            "SELECT students",
            "SELECT users WHERE name salary",
            "SELECT users WHERE salary > 3000",
            "SELECT users ROW 2",
            "SELECT users CELL 2 salary",
        ],
        "notes": [
            "WHERE followed by column names displays those columns for every row.",
            "WHERE with an operator filters rows and displays all their columns.",
            "Row numbers start at 1. CELL takes a row number and a column name.",
            "Operators: = != > < >= <=",
        ],
    },
    "DELETE": {
        "info": "Delete rows by number or by condition",
        "usage": ["DELETE <table> ROW <n>",
                  "DELETE <table> WHERE <column> <op> <value>"],
        "examples": ["DELETE students ROW 2",
                     "DELETE students WHERE age > 20"],
        "notes": ["Row numbers start at 1.",
                  "Operators: = != > < >= <=",
                  "Put spaces around the operator."],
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
            return lambda row: compare(row[column], value)
    raise ColumnError(f"Column '{column}' does not exist.")


import re

def _compact(text):
    def collapse(match):
        return re.sub(r"\s*\n\s*", " ", match.group(0))
    return re.sub(r"\[[^\[\]{}]*\]", collapse, text)
