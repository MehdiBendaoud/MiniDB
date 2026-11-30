import shlex
from commands import COMMANDS
from errors import MiniDBError


def run_shell(db):
    while True:
        line = input("minidb> ").strip()
        if not line:
            continue
        if line.upper() == "EXIT":
            break
        try:
            parts = shlex.split(line)
            if parts[0].upper() == "INSERT":
                lexer = shlex.shlex(line, posix=True, punctuation_chars=",")
                lexer.whitespace_split = True
                lexer.commenters = ""
                parts = list(lexer)
            name, args = parts[0].upper(), parts[1:]
            if name not in COMMANDS:
                print(f"Unknown command: {name}")
                continue
            COMMANDS[name](db, args)
        except (MiniDBError, ValueError) as e:
            print(f"Error: {e}")