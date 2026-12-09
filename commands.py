import os
import csv
import math
import re

from errors import (
    ColumnError,
    StorageError,
    TableExistsError,
    TableNotFoundError,
    TypeMismatchError,
)
from config import (
    TYPES,
    build_condition,
    convert_value,
    HELP,
    DEFAULT_PATH,
    DATABASE_DIR,
    OPERATORS,
    MIN_INTEGER_VALUE,
    MAX_INTEGER_VALUE,
)
from storage import save_database, load_database
from table import DisplayColumn, TableDisplay


_INSERT_ROW_SEPARATOR = object()


class _LiteralInsertValue(str):
    pass




def cmd_create(db, args):
    usage = (
        "Usage: CREATE <table> <column[(unit)]:type> "
        "[<column[(unit)]:type> ...]"
    )
    if len(args) < 2:
        raise ValueError(usage)

    columns = []
    units = {}
    constraints = {}
    name = args[0]

    index = 1
    while index < len(args):
        arg = args[index]
        data_name, column_type, unit = _parse_column_definition(arg)
        if unit is not None:
            units[data_name] = unit
        columns.append((data_name, column_type))
        index += 1
        if index < len(args) and args[index].upper() == "UNIQUE":
            constraints[data_name] = "UNIQUE"
            index += 1
        elif (
            index + 1 < len(args)
            and args[index].upper() == "PRIMARY"
            and args[index + 1].upper() == "KEY"
        ):
            constraints[data_name] = "PRIMARY KEY"
            index += 2
    db.create_table(name, columns, units, constraints)
    print(f"--> table {name} created.")


def _parse_column_definition(arg):
    column_spec, separator, type_name = arg.partition(":")
    if not separator or ":" in type_name or not column_spec:
        raise ValueError(f"Invalid column definition: {arg}")
    if type_name not in TYPES:
        raise ValueError(f"Unknown type: {type_name}")

    unit = None
    if "(" in column_spec or ")" in column_spec:
        if (
            column_spec.count("(") != 1
            or column_spec.count(")") != 1
            or not column_spec.endswith(")")
        ):
            raise ValueError(f"Invalid column definition: {arg}")
        data_name, unit = column_spec[:-1].split("(", 1)
        if not data_name or not unit:
            raise ValueError(f"Invalid column definition: {arg}")
    else:
        data_name = column_spec

    column_type = TYPES[type_name]
    if unit is not None and column_type not in (int, float):
        raise ValueError(
            f"Column '{data_name}' must use int or float to have a unit."
        )
    return data_name, column_type, unit


def cmd_alter(db, args):
    usage = (
        "Usage: ALTER <table> ADD COLUMN <column[(unit)]:type> "
        "[UNIQUE | PRIMARY KEY]"
    )
    if (
        len(args) not in (4, 5, 6)
        or args[1].upper() != "ADD"
        or args[2].upper() != "COLUMN"
    ):
        raise ValueError(usage)

    column_name, column_type, unit = _parse_column_definition(args[3])
    table = db.get_table(args[0])
    table.add_column(column_name, column_type, unit)
    try:
        if len(args) == 5 and args[4].upper() == "UNIQUE":
            table.set_column_constraint(column_name, "UNIQUE")
        elif (
            len(args) == 6
            and args[4].upper() == "PRIMARY"
            and args[5].upper() == "KEY"
        ):
            table.set_column_constraint(column_name, "PRIMARY KEY")
        elif len(args) >= 5:
            raise ValueError(usage)
    except (ValueError, ColumnError):
        table.delete_columns(column_name)
        raise
    print(f"--> column '{column_name}' added to table '{table.name}'.")


    
def cmd_insert(db, args):
    if len(args) < 2:
        raise ValueError(
            "Usage: INSERT <table> <value1> <value2> ... "
            "[, <value1> <value2> ...]"
        )
    table = db.get_table(args[0])
    raw_rows = [[]]
    for value in args[1:]:
        if isinstance(value, _LiteralInsertValue):
            raw_rows[-1].append(str(value))
        elif value is _INSERT_ROW_SEPARATOR or value == ",":
            if not raw_rows[-1]:
                raise ValueError("INSERT rows cannot be empty.")
            raw_rows.append([])
        elif value and all(character == "," for character in value):
            raise ValueError("Use a single comma only to separate INSERT rows.")
        else:
            raw_rows[-1].append(value)

    if not raw_rows[-1]:
        raise ValueError("INSERT rows cannot be empty.")

    rows = []
    for raw_row in raw_rows:
        if len(raw_row) != len(table.columns):
            raise ColumnError(
                f"Expected {len(table.columns)} values, got {len(raw_row)}"
            )
        rows.append([
            convert_value(value, col_type)
            for (_, col_type), value in zip(table.columns, raw_row)
        ])

    for row in rows:
        table.insert(row)
        print(f"--> row {row} inserted")

def _convert_update_value(table, column_index, raw_value):
    if raw_value.upper() == "NULL":
        return None

    column_name, column_type = table.columns[column_index]
    try:
        return convert_value(raw_value, column_type)
    except (TypeError, ValueError) as error:
        raise ValueError(
            f"Invalid value '{raw_value}' for column '{column_name}'; "
            f"expected {column_type.__name__} or NULL."
        ) from error


def cmd_update(db, args):
    usage = (
        "Usage: UPDATE <table> CELL <address> <value> | "
        "CELL <n> <column> <value> | ROW <n> <value> [...] | "
        "COLUMN <letter-or-name> <value> | "
        "RANGE <start>:<end> <value> [...]"
    )
    if len(args) < 3:
        raise ValueError(usage)

    table = db.get_table(args[0])
    mode = args[1].upper()

    if mode == "CELL" and len(args) == 4:
        _, column_index = table.get_cell_coordinates(args[2])
        value = _convert_update_value(table, column_index, args[3])
        updated = table.update_cell_by_address(args[2], value)
        print(f"{updated} cell(s) updated.")
    elif mode == "CELL" and len(args) == 5:
        row_number = int(args[2])
        column_index = table.get_column_index(args[3])
        value = _convert_update_value(table, column_index, args[4])
        updated = table.update_cell(row_number, args[3], value)
        print(f"{updated} cell(s) updated.")
    elif mode == "ROW" and len(args) >= 4:
        row_number = int(args[2])
        raw_values = args[3:]
        if len(raw_values) == 1 and raw_values[0].upper() == "NULL":
            values = [None] * len(table.columns)
        else:
            if len(raw_values) != len(table.columns):
                raise ValueError(
                    f"Expected {len(table.columns)} row values, "
                    f"got {len(raw_values)}."
                )
            values = [
                _convert_update_value(table, column_index, raw_value)
                for column_index, raw_value in enumerate(raw_values)
            ]
        updated = table.update_row(row_number, values)
        print(f"{updated} cell(s) updated in row {row_number}.")
    elif mode == "COLUMN" and len(args) == 4:
        column_index = table.get_column_index(args[2])
        value = _convert_update_value(table, column_index, args[3])
        updated = table.update_column(args[2], value)
        print(f"{updated} cell(s) updated in column '{args[2]}'.")
    elif mode == "RANGE" and len(args) >= 4:
        start_address, separator, end_address = args[2].partition(":")
        if not separator or ":" in end_address:
            raise ValueError("Range must use the form <start-cell>:<end-cell>.")
        coordinates = table.get_range_coordinates(
            start_address, end_address
        )
        raw_values = args[3:]
        if len(raw_values) == 1:
            raw_values *= len(coordinates)
        elif len(raw_values) != len(coordinates):
            raise ValueError(
                f"Range has {len(coordinates)} cells; provide one value "
                "to fill it or one value per cell."
            )
        values = [
            _convert_update_value(table, column_index, raw_value)
            for (_, column_index), raw_value in zip(coordinates, raw_values)
        ]
        updated = table.update_range(start_address, end_address, values)
        print(f"{updated} cell(s) updated.")
    else:
        raise ValueError(usage)


AGGREGATE_NAMES = {"COUNT", "SUM", "AVG", "MIN", "MAX"}


def _parse_aggregate_expression(expression):
    match = re.fullmatch(r"([A-Za-z]+)\s*\(\s*([^()]*)\s*\)", expression)
    if match is None:
        return None
    function, column = match.groups()
    function = function.upper()
    column = column.strip()
    if function not in AGGREGATE_NAMES:
        return None
    if column == "" or (column == "*" and function != "COUNT"):
        raise ValueError(
            f"{function} requires a column name"
            if column == ""
            else f"{function}(*) is only supported by COUNT"
        )
    return function, column


def _aggregate_label(expression):
    function, column = _parse_aggregate_expression(expression)
    return f"{function}({column})"


def _aggregate_value(table, function, column, row_dicts):
    if function == "COUNT":
        if column == "*":
            return len(row_dicts)
        table.get_column_index(column)
        return sum(
            table._as_dict(row)[column] is not None
            for row in row_dicts
        )

    table.get_column_index(column)
    values = [
        table._as_dict(row)[column]
        for row in row_dicts
        if table._as_dict(row)[column] is not None
    ]
    if not values:
        return None

    column_type = table.columns[table.get_column_index(column)][1]
    if function in ("SUM", "AVG"):
        if column_type not in (int, float) or any(
            isinstance(value, bool) for value in values
        ):
            raise ValueError(
                f"{function} requires a numeric column; '{column}' is "
                f"{column_type.__name__}."
            )
    if function == "SUM":
        return sum(values)
    if function == "AVG":
        return sum(values) / len(values)
    if function == "MIN":
        return min(values)
    if function == "MAX":
        return max(values)
    raise ValueError(f"Unknown aggregate '{function}'.")


# table select command methode to convert row into real row to select table from database.
def cmd_select(db, args):
    usage = (
        "Usage: SELECT <table> [WHERE <column> [<column> ...] | "
        "WHERE <column> <op> <value> | ROW <n> | CELL <address> | "
        "CELL <n> <column> | ORDER BY <column> [ASC|DESC]]"
    )
    if not args:
        raise ValueError(usage)

    table = db.get_table(args[0])
    upper_args = [arg.upper() for arg in args]
    aggregate_tokens = [
        arg for arg in args[1:]
        if _parse_aggregate_expression(arg) is not None
    ]
    if "GROUP" in upper_args or aggregate_tokens:
        working = args[1:]
        where_index = next(
            (index for index, arg in enumerate(working)
             if arg.upper() == "WHERE"),
            None,
        )
        condition = None
        if where_index is not None:
            where_selection = working[where_index + 1:]
            if len(where_selection) != 3 or where_selection[1] not in OPERATORS:
                raise ValueError(
                    "Aggregate WHERE must use "
                    "<column> <operator> <value>."
                )
            condition = build_condition(
                table,
                where_selection[0],
                where_selection[1],
                where_selection[2],
            )
            working = working[:where_index]

        group_index = next(
            (index for index, arg in enumerate(working)
             if arg.upper() == "GROUP"),
            None,
        )
        group_columns = []
        aggregate_expressions = [
            arg for arg in working
            if _parse_aggregate_expression(arg) is not None
        ]
        if group_index is not None:
            if (
                group_index + 1 >= len(working)
                or working[group_index + 1].upper() != "BY"
            ):
                raise ValueError("Use GROUP BY <column>.")
            group_columns = []
            for arg in working[group_index + 2:]:
                parsed = _parse_aggregate_expression(arg)
                if parsed is not None:
                    break
                group_columns.append(arg)
        if not group_columns and not aggregate_expressions:
            raise ValueError(
                "Use COUNT(*), SUM(<column>), AVG(<column>), "
                "MIN(<column>), MAX(<column>), or GROUP BY."
            )

        filtered_rows, filtered_numbers = table.select_with_row_numbers(
            condition=condition
        )
        full_filtered_rows = [
            table.rows[row_number - 1]
            for row_number in filtered_numbers
        ]

        if not group_columns:
            output_names = [
                _aggregate_label(expression)
                for expression in aggregate_expressions
            ]
            values = []
            for expression in aggregate_expressions:
                function, column = _parse_aggregate_expression(expression)
                values.append(
                    _aggregate_value(
                        table,
                        function,
                        column,
                        full_filtered_rows,
                    )
                )
            return table.display_custom(
                output_names,
                [values] if aggregate_expressions else [],
                [1] if aggregate_expressions else [],
            )

        group_indices = [
            table.get_column_index(column)
            for column in group_columns
        ]
        groups = {}
        for row_number, row in zip(filtered_numbers, full_filtered_rows):
            key = tuple(row[index] for index in group_indices)
            if key not in groups:
                groups[key] = []
            groups[key].append(row)

        output_names = list(group_columns) + [
            _aggregate_label(expression)
            for expression in aggregate_expressions
        ]
        output_rows = []
        output_numbers = []
        for group_key, rows in groups.items():
            output_row = list(group_key)
            for expression in aggregate_expressions:
                function, column = _parse_aggregate_expression(expression)
                output_row.append(
                    _aggregate_value(table, function, column, rows)
                )
            output_rows.append(output_row)
            output_numbers.append(
                next(
                    row_number
                    for row_number, row in zip(
                        filtered_numbers,
                        full_filtered_rows,
                    )
                    if tuple(row[index] for index in group_indices)
                    == group_key
                )
            )
        return table.display_custom(
            output_names,
            output_rows,
            output_numbers,
        )

    if len(args) == 1:
        return table.display()

    mode = args[1].upper()
    if mode == "ROW" and len(args) == 3:
        row_number = int(args[2])
        row = table.get_row(row_number)
        return table.display(rows=[row], row_numbers=[row_number])
    elif mode == "CELL" and len(args) == 3:
        row_number, column_index = table.get_cell_coordinates(args[2])
        value = table.get_row(row_number)[column_index]
        column_name = table.columns[column_index][0]
        return table.display(
            rows=[[value]],
            columns=[column_name],
            row_numbers=[row_number],
            column_indices=[column_index],
        )
    elif mode == "CELL" and len(args) == 4:
        row_number = int(args[2])
        value = table.get_cell(row_number, args[3])
        return table.display(
            rows=[[value]],
            columns=[args[3]],
            row_numbers=[row_number],
        )
    elif (
        mode == "ORDER"
        and len(args) in (4, 5)
        and args[2].upper() == "BY"
    ):
        direction = args[4].upper() if len(args) == 5 else "ASC"
        if direction not in ("ASC", "DESC"):
            raise ValueError(usage)
        rows, row_numbers = table.sort_with_row_numbers(
            args[3], descending=direction == "DESC"
        )
        return table.display(rows=rows, row_numbers=row_numbers)
    elif mode == "WHERE":
        selection = args[2:]
        if len(selection) == 3 and selection[1] in OPERATORS:
            condition = build_condition(
                table, selection[0], selection[1], selection[2]
            )
            rows, row_numbers = table.select_with_row_numbers(
                condition=condition
            )
            return table.display(rows=rows, row_numbers=row_numbers)
        elif selection and not any(token in OPERATORS for token in selection):
            rows, row_numbers = table.select_with_row_numbers(*selection)
            return table.display(
                rows=rows,
                columns=selection,
                row_numbers=row_numbers,
            )
        else:
            raise ValueError(usage)
    else:
        raise ValueError(usage)
        



# row delete command methode to convert (index/condition) input into real input to delete from table.
def cmd_delete(db, args, confirm=None):
    usage = (
        "Usage: DELETE <table> ROW <n> | CELL <address> | "
        "CELL <n> <column> | COLUMN <letter-or-name> [...] | "
        "WHERE <column> <op> <value> | KEY <column>:<value> [...]"
    )
    if len(args) < 2:
        raise ValueError(usage)

    table = db.get_table(args[0])
    mode = args[1].upper()
    valid_syntax = (
        (mode == "ROW" and len(args) == 3)
        or (mode == "CELL" and len(args) in (3, 4))
        or (mode == "COLUMN" and len(args) >= 3)
        or (mode == "WHERE" and len(args) == 5)
        or (mode == "KEY" and len(args) >= 3)
    )
    if not valid_syntax:
        raise ValueError(usage)
    row_index = None
    if mode == "ROW":
        row_index = int(args[2])
        table.get_row(row_index)
    elif mode == "CELL" and len(args) == 3:
        table.get_cell_by_address(args[2])
    elif mode == "CELL" and len(args) == 4:
        table.get_cell(int(args[2]), args[3])
    elif mode == "COLUMN":
        column_indices = {
            table.get_column_index(column) for column in args[2:]
        }
        if len(column_indices) == len(table.columns):
            raise ValueError("Cannot delete all columns from a table.")
    elif mode == "WHERE":
        build_condition(table, args[2], args[3], args[4])
    elif mode == "KEY":
        seen_columns = set()
        for key in args[2:]:
            column, separator, value = key.partition(":")
            if not separator or not column or column in seen_columns:
                raise ValueError(
                    "KEY values must use unique column:value pairs."
                )
            seen_columns.add(column)
            build_condition(table, column, "=", value)
    if confirm is not None and not confirm(
        f"> sure you want to delete data from {table.name}? (y/n): "
    ):
        print("> delete cancelled.")
        return False

    if mode == "ROW" and len(args) == 3:
        removed = table.delete(index=row_index)
        print(f"{removed} row(s) deleted")
    elif mode == "CELL" and len(args) == 3:
        table.delete_cell_by_address(args[2])
        print(f"Cell {args[2].upper()} set to NULL.")
    elif mode == "CELL" and len(args) == 4:
        table.delete_cell(int(args[2]), args[3])
        print(f"Cell at row {args[2]}, column '{args[3]}' set to NULL.")
    elif mode == "COLUMN" and len(args) >= 3:
        removed = table.delete_columns(*args[2:])
        print(f"{removed} column(s) deleted")
    elif mode == "WHERE" and len(args) == 5:
        condition = build_condition(table, args[2], args[3], args[4])
        count = table.delete(condition)
        print(f"{count} row(s) deleted")
    elif mode == "KEY" and len(args) >= 3:
        conditions = []
        seen_columns = set()
        for key in args[2:]:
            column, separator, value = key.partition(":")
            if not separator or not column or column in seen_columns:
                raise ValueError(
                    "KEY values must use unique column:value pairs."
                )
            seen_columns.add(column)
            conditions.append(build_condition(table, column, "=", value))

        count = table.delete(
            condition=lambda row: all(condition(row) for condition in conditions)
        )
        print(f"{count} row(s) deleted")
    else:
        raise ValueError(usage)
    

def cmd_sort(db, args):
    usage = "Usage: SORT <table> <column> [ASC|DESC]"
    if len(args) not in (2, 3):
        raise ValueError(usage)

    direction = args[2].upper() if len(args) == 3 else "ASC"
    if direction not in ("ASC", "DESC"):
        raise ValueError(usage)

    table = db.get_table(args[0])
    count = table.sort_rows(args[1], descending=direction == "DESC")
    print(f"--> {count} row(s) sorted by '{args[1]}' ({direction}).")


def _resolve_csv_path(file_name, default_name=None):
    path = file_name or default_name
    if not path:
        raise ValueError("A CSV file name is required.")
    if not path.lower().endswith(".csv"):
        path += ".csv"
    if not os.path.dirname(path):
        path = os.path.join(DATABASE_DIR, path)
    return os.path.abspath(path)


def cmd_export(db, args):
    if len(args) not in (1, 2):
        raise ValueError("Usage: EXPORT <table> [file]")

    table = db.get_table(args[0])
    path = _resolve_csv_path(
        args[1] if len(args) == 2 else f"{table.name}.csv"
    )
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        with open(path, "w", encoding="utf-8", newline="") as csv_file:
            writer = csv.writer(csv_file)
            writer.writerow([name for name, _ in table.columns])
            for row in table.rows:
                writer.writerow([
                    "" if value is None else value
                    for value in row
                ])
    except (OSError, csv.Error) as error:
        raise ValueError(
            f"Could not export '{table.name}' to '{path}': {error}"
        ) from error
    print(f"--> table '{table.name}' exported to {path}.")
    return path


def _detect_csv_type(values):
    nonempty = [value for value in values if value != ""]
    if not nonempty:
        return str

    boolean_values = {"true", "false", "1", "0"}
    has_boolean_word = any(
        value.strip().casefold() in ("true", "false")
        for value in nonempty
    )
    if has_boolean_word and all(
        value.strip().casefold() in boolean_values
        for value in nonempty
    ):
        return bool

    integer_values = True
    for value in nonempty:
        try:
            parsed = int(value.strip())
            if not MIN_INTEGER_VALUE <= parsed <= MAX_INTEGER_VALUE:
                return str
        except (TypeError, ValueError):
            integer_values = False
            break
    if integer_values:
        return int

    float_values = True
    for value in nonempty:
        try:
            parsed = float(value.strip())
            if not math.isfinite(parsed):
                float_values = False
                break
        except (TypeError, ValueError):
            float_values = False
            break
    if float_values:
        return float
    return str


def cmd_import(db, args):
    if len(args) not in (1, 2):
        raise ValueError("Usage: IMPORT <file> [table]")

    import_name = args[0]
    if not os.path.dirname(import_name):
        candidate = os.path.abspath(import_name)
        database_candidate = os.path.join(DATABASE_DIR, import_name)
        if not os.path.exists(candidate) and os.path.exists(database_candidate):
            candidate = database_candidate
        import_name = candidate
    path = os.path.abspath(import_name)
    if not path.lower().endswith(".csv"):
        path += ".csv"

    try:
        with open(path, "r", encoding="utf-8", newline="") as csv_file:
            reader = csv.reader(csv_file)
            try:
                header = next(reader)
            except StopIteration:
                raise ValueError(f"CSV file '{path}' is empty.")
            rows = list(reader)
    except (OSError, UnicodeDecodeError, csv.Error) as error:
        raise ValueError(f"Could not import CSV file '{path}': {error}") from error

    if not header or any(not name.strip() for name in header):
        raise ValueError("CSV header must contain one non-empty name per column.")
    header = [name.strip() for name in header]
    if len(set(header)) != len(header):
        raise ValueError("CSV header contains duplicate column names.")

    table_name = args[1] if len(args) == 2 else os.path.splitext(
        os.path.basename(path)
    )[0]
    table_name = table_name.strip()
    if not table_name:
        raise ValueError("Imported table name must be non-empty text.")

    if db.table_exist(table_name):
        table = db.get_table(table_name)
        existing_names = [name for name, _ in table.columns]
        if header != existing_names:
            raise ValueError(
                "CSV header must match the existing table columns in order: "
                + ", ".join(existing_names)
            )
        columns = table.columns
    else:
        columns = [
            (name, _detect_csv_type([
                row[index] if index < len(row) else ""
                for row in rows
            ]))
            for index, name in enumerate(header)
        ]
        table = None

    converted_rows = []
    for row_number, row in enumerate(rows, start=2):
        if len(row) != len(header):
            raise ValueError(
                f"CSV row {row_number} has {len(row)} values; "
                f"expected {len(header)}."
            )
        converted = []
        for (column_name, column_type), raw_value in zip(columns, row):
            if raw_value == "":
                converted.append(None)
                continue
            try:
                converted.append(convert_value(raw_value, column_type))
            except (TypeError, ValueError) as error:
                raise ValueError(
                    f"Invalid value in CSV row {row_number}, "
                    f"column '{column_name}': {error}"
                ) from error
        converted_rows.append(converted)

    if table is None:
        db.create_table(table_name, columns)
        table = db.get_table(table_name)

    for row in converted_rows:
        table.insert(row)
    print(
        f"--> imported {len(converted_rows)} row(s) into "
        f"table '{table_name}' from {path}."
    )
    return len(converted_rows)


def cmd_save(db, args, confirm=None):
    if len(args) > 1:
        raise ValueError("Usage: SAVE [file]")

    path = args[0] if args else getattr(db, "path", None) or DEFAULT_PATH
    if not path.lower().endswith(".json"):
        path += ".json"
    if args and not os.path.dirname(path):
        path = os.path.join(DATABASE_DIR, path)
    path = os.path.abspath(path)
    current_path = os.path.abspath(
        getattr(db, "path", None) or DEFAULT_PATH
    )
    is_current_file = os.path.normcase(path) == os.path.normcase(current_path)

    if args and not is_current_file and os.path.exists(path):
        while True:
            prompt = f"> overwrite existing database file '{path}'? (y/n): "
            choice = _confirmation_choice(prompt, confirm)
            if choice == "y":
                break
            if choice == "n":
                print("> save cancelled.")
                return False
            print("> invalid input, please type y or n.")

    previous_name = db.name
    if args and not is_current_file:
        db.name = os.path.splitext(os.path.basename(path))[0]
    try:
        save_database(db, path)
    except (OSError, StorageError, TypeError, ValueError):
        db.name = previous_name
        raise
    db.path = path
    print(f"> {db.name} saved to {path} ({len(db.tables)} table(s)).")
    return True



def _confirmation_choice(prompt, confirm):
    if confirm is None:
        try:
            return input(prompt).strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            return "n"
    return "y" if confirm(prompt) else "n"


def cmd_load(db, args, confirm=None):
    if len(args) > 1:
        raise ValueError("Usage: LOAD [file]")

    path = args[0] if args else getattr(db, "path", None) or DEFAULT_PATH
    if not path.lower().endswith(".json"):
        path += ".json"
    if args and not os.path.dirname(path):
        path = os.path.join(DATABASE_DIR, path)

    loaded = load_database(path)   

    was_loaded = False
    while True:
        prompt = (
            f"> replace {db.name} ({len(db.tables)} table(s)) with {path}? "
            "unsaved changes are lost (y/n): "
        )
        choice = _confirmation_choice(prompt, confirm)
        if choice == "y":
            db.name = loaded.name
            db.tables = loaded.tables
            db.path = loaded.path
            print(f"> loaded {db.name} from {path} ({len(db.tables)} table(s)).")
            was_loaded = True
            break
        elif choice == "n":
            print("> load cancelled.")
            break
        else:
            print("> invalid input, please type y or n.")
    return was_loaded


def cmd_drop(db, args, confirm=None):
    if len(args) != 1:
        raise ValueError("Usage: DROP <table>")

    name = args[0]
    db.get_table(name)   

    while True:
        prompt = f"> sure you want to drop {name} from {db.name}? (y/n): "
        choice = _confirmation_choice(prompt, confirm)
        if choice == "y":
            db.drop_table(name)
            print(f"> {name} deleted from {db.name}.")
            break
        elif choice == "n":
            print("> drop cancelled.")
            break
        else:
            print("> invalid input, please type y or n.")
    
    
def cmd_help(db, args):
    if len(args) == 0:
        lines = ["Available commands:"]
        for name, entry in HELP.items():
            lines.append(f"  {name.ljust(8)} {entry['info']}")
        lines.append("Type HELP <command> for details.")
    elif len(args) == 1:
        name = args[0].upper()
        if name not in HELP:
            raise ValueError(f"Unknown command: {args[0]}")
        entry = HELP[name]
        lines = [f"{name} - {entry['info']}", "Usage:"]
        lines.extend(f"  {line}" for line in entry["usage"])
        lines.append("Examples:")
        lines.extend(f"  {line}" for line in entry["examples"])
        for note in entry.get("notes", []):
            lines.append(f"Note: {note}")
    else:
        raise ValueError("Usage: HELP [command]")

    for line in lines:
        print(line)
    return "\n".join(lines)

    
    
COMMANDS = {
    "CREATE": cmd_create,
    "ALTER": cmd_alter,
    "INSERT": cmd_insert,
    "UPDATE": cmd_update,
    "SELECT": cmd_select,
    "SORT": cmd_sort,
    "EXPORT": cmd_export,
    "IMPORT": cmd_import,
    "DELETE": cmd_delete,
    "DROP"  : cmd_drop,
    "HELP"  : cmd_help,
    "SAVE"  : cmd_save,
    "LOAD"  : cmd_load
}
    
    
