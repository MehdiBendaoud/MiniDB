import shlex
from commands import COMMANDS
from errors import TableNotFoundError, ColumnError, TypeMismatchError, TableExistsError


def run_shell(db):
    while True:
        line = input("minidb> ").strip()
        if not line:
            continue
        if line.upper() == "EXIT":
            break
        try:
            parts = shlex.split(line)
            name, args = parts[0].upper(), parts[1:]
            if name not in COMMANDS:
                print(f"Unknown command: {name}")
                continue
            COMMANDS[name](db, args)
        except (ValueError, TableNotFoundError, ColumnError, TypeMismatchError, TableExistsError) as e:
            print(f"Error: {e}")