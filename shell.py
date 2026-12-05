import shlex

from commands import (
    COMMANDS,
    _INSERT_ROW_SEPARATOR,
    _LiteralInsertValue,
)
from errors import MiniDBError


def _split_insert_line(line):
    segments = []
    current = []
    quote = None
    escaped = False

    for character in line:
        if escaped:
            current.append(character)
            escaped = False
        elif quote is not None:
            current.append(character)
            if quote == '"' and character == "\\":
                escaped = True
            elif character == quote:
                quote = None
        elif character == "\\":
            current.append(character)
            escaped = True
        elif character in ("'", '"'):
            current.append(character)
            quote = character
        elif character == ",":
            segments.append("".join(current))
            current = []
        else:
            current.append(character)

    segments.append("".join(current))

    parts = []
    for index, segment in enumerate(segments):
        if index:
            parts.append(_INSERT_ROW_SEPARATOR)
        for token in shlex.split(segment):
            if token and all(character == "," for character in token):
                parts.append(_LiteralInsertValue(token))
            else:
                parts.append(token)
    return parts


def run_shell(db):
    while True:
        try:
            line = input("minidb> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not line:
            continue
        if line.upper() == "EXIT":
            break
        try:
            parts = shlex.split(line)
            if parts[0].upper() == "INSERT":
                parts = _split_insert_line(line)
            name, args = parts[0].upper(), parts[1:]
            if name not in COMMANDS:
                print(f"Unknown command: {name}")
                continue
            COMMANDS[name](db, args)
        except (MiniDBError, ValueError) as e:
            print(f"Error: {e}")