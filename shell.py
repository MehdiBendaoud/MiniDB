from contextlib import redirect_stdout
from copy import deepcopy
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


def _split_shell_words(line):
    lexer = shlex.shlex(line, posix=True)
    lexer.whitespace_split = True
    lexer.commenters = ""
    lexer.escape = ""
    return list(lexer)


def _split_insert_line(line):
    segments = []
    current = []
    quote = None

    for character in line:
        if quote is not None:
            current.append(character)
            if character == quote:
                quote = None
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
        for token in _split_shell_words(segment):
            if token and all(character == "," for character in token):
                parts.append(_LiteralInsertValue(token))
            else:
                parts.append(token)
    return parts


def _dispatch_line(db, line, confirm):
    parts = _split_shell_words(line)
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
    if name == "UNDO":
        if args:
            return ShellResult(error="Usage: UNDO", command=name)
        changed = db.undo()
        if changed:
            print("--> undo complete.")
        else:
            print("--> nothing to undo.")
        return ShellResult(data=changed, command=name)
    if name == "REDO":
        if args:
            return ShellResult(error="Usage: REDO", command=name)
        changed = db.redo()
        if changed:
            print("--> redo complete.")
        else:
            print("--> nothing to redo.")
        return ShellResult(data=changed, command=name)
    if name not in COMMANDS:
        return ShellResult(
            error=f"Unknown command: {name}",
            prefix_error=False,
            command=name,
        )

    if name in ("DELETE", "DROP", "LOAD", "SAVE"):
        data = COMMANDS[name](db, args, confirm=confirm)
    else:
        data = COMMANDS[name](db, args)
    return ShellResult(data=data, command=name)


def execute_line(db, line, confirm=None, capture_output=False):
    output = StringIO() if capture_output else None
    mutating_commands = {
        "CREATE", "ALTER", "INSERT", "UPDATE", "SELECT", "SORT",
        "DELETE", "DROP", "LOAD", "IMPORT",
    }
    try:
        command_name = _split_shell_words(line)[0].upper()
    except (ValueError, IndexError):
        command_name = ""
    before = deepcopy(db.to_dict()) if command_name in mutating_commands else None
    try:
        if capture_output:
            with redirect_stdout(output):
                result = _dispatch_line(db, line, confirm)
        else:
            result = _dispatch_line(db, line, confirm)
    except (MiniDBError, ValueError) as error:
        try:
            parts = _split_shell_words(line)
        except ValueError:
            parts = []
        command = parts[0].upper() if parts else ""
        result = ShellResult(error=str(error), command=command)
    if before is not None and result.error is None:
        db.record_mutation(before)

    if output is not None:
        result.output = output.getvalue()
    return result


def _confirm_unsaved_exit(db, saved_snapshot):
    if db.to_dict() == saved_snapshot:
        return True, saved_snapshot

    while True:
        try:
            choice = input(
                "Unsaved changes. Save before leaving? "
                "(y = save, n = discard, c = cancel): "
            ).strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            return False, saved_snapshot

        if choice == "y":
            result = execute_line(db, "SAVE")
            if result.error is not None or result.data is not True:
                message = result.error or "Could not save database."
                if result.prefix_error:
                    message = f"Error: {message}"
                print(message)
                return False, saved_snapshot
            return True, deepcopy(db.to_dict())
        if choice == "n":
            return True, saved_snapshot
        if choice == "c":
            return False, saved_snapshot
        print("> invalid input, please type y, n, or c.")


def run_shell(db):
    saved_snapshot = getattr(db, "_shell_saved_snapshot", None)
    if saved_snapshot is None:
        saved_snapshot = deepcopy(db.to_dict())
    else:
        saved_snapshot = deepcopy(saved_snapshot)
    db._shell_saved_snapshot = deepcopy(saved_snapshot)
    while True:
        try:
            line = input("minidb> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            can_leave, saved_snapshot = _confirm_unsaved_exit(
                db,
                saved_snapshot,
            )
            db._shell_saved_snapshot = deepcopy(saved_snapshot)
            if can_leave:
                return "quit", None
            continue
        if not line:
            continue
        result = execute_line(db, line)
        if result.error is not None:
            message = result.error
            if result.prefix_error:
                message = f"Error: {message}"
            print(message)
        if (
            result.command in ("LOAD", "SAVE")
            and result.data is True
            and result.error is None
        ):
            saved_snapshot = deepcopy(db.to_dict())
            db._shell_saved_snapshot = deepcopy(saved_snapshot)
        if result.action != "continue":
            can_leave, saved_snapshot = _confirm_unsaved_exit(
                db,
                saved_snapshot,
            )
            db._shell_saved_snapshot = deepcopy(saved_snapshot)
            if not can_leave:
                continue
            return result.action, result.target