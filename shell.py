from contextlib import redirect_stdout
from dataclasses import dataclass
from io import StringIO
import shlex

from commands import (
    COMMANDS,
    _INSERT_ROW_SEPARATOR,
    _LiteralInsertValue,
)
from errors import MiniDBError


@dataclass
class ShellResult:
    action: str = "continue"
    target: str = None
    output: str = ""
    error: str = None
    prefix_error: bool = True
    data: object = None
    command: str = ""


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


def _dispatch_line(db, line, confirm):
    parts = shlex.split(line)
    if not parts:
        return ShellResult()

    name, args = parts[0].upper(), parts[1:]
    if name == "EXIT":
        if not args:
            return ShellResult(action="choose", command=name)
        if len(args) == 1 and args[0].upper() == "ALL":
            return ShellResult(action="quit", command=name)
        if len(args) == 2 and args[0].upper() == "TO":
            return ShellResult(action="switch", target=args[1], command=name)
        return ShellResult(
            error="Usage: EXIT [TO <db name>|ALL]",
            command=name,
        )

    if name == "INSERT":
        parts = _split_insert_line(line)
        name, args = parts[0].upper(), parts[1:]
    if name not in COMMANDS:
        return ShellResult(
            error=f"Unknown command: {name}",
            prefix_error=False,
            command=name,
        )

    if name in ("DELETE", "DROP", "LOAD"):
        data = COMMANDS[name](db, args, confirm=confirm)
    else:
        data = COMMANDS[name](db, args)
    return ShellResult(data=data, command=name)


def execute_line(db, line, confirm=None, capture_output=False):
    output = StringIO() if capture_output else None
    try:
        if capture_output:
            with redirect_stdout(output):
                result = _dispatch_line(db, line, confirm)
        else:
            result = _dispatch_line(db, line, confirm)
    except (MiniDBError, ValueError) as error:
        try:
            parts = shlex.split(line)
        except ValueError:
            parts = []
        command = parts[0].upper() if parts else ""
        result = ShellResult(error=str(error), command=command)

    if output is not None:
        result.output = output.getvalue()
    return result


def run_shell(db):
    while True:
        try:
            line = input("minidb> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return "quit", None
        if not line:
            continue
        result = execute_line(db, line)
        if result.error is not None:
            message = result.error
            if result.prefix_error:
                message = f"Error: {message}"
            print(message)
        if result.action != "continue":
            return result.action, result.target