from dataclasses import dataclass
import math
import re
import unicodedata

from config import MAX_INTEGER_VALUE, MIN_INTEGER_VALUE, TYPE_NAMES, TYPES
from errors import ColumnError, TypeMismatchError


def text_sort_key(value):
    normalized = unicodedata.normalize("NFD", value.casefold())
    return "".join(
        character
        for character in normalized
        if not unicodedata.combining(character)
    )


@dataclass(frozen=True)
class DisplayColumn:
    index: int
    label: str
    name: str
    column_type: type
    unit: str = None


@dataclass(frozen=True)
class TableDisplay:
    table_name: str
    columns: tuple
    rows: tuple
    row_numbers: tuple


class Table:
    def __init__(self, name, columns, units=None, constraints=None):
        self.name = name
        column_names = [column_name for column_name, _ in columns]
        if len(set(column_names)) != len(column_names):
            raise ColumnError("Column names must be unique.")
        self.columns = columns
        if units is not None and not isinstance(units, dict):
            raise TypeError("Column units must be a dictionary.")
        self.units = {} if units is None else dict(units)
        self.rows = []
        self.constraints = {}
        if constraints is not None:
            if not isinstance(constraints, dict):
                raise ValueError("Column constraints must be a dictionary.")
            for column, constraint in constraints.items():
                normalized = str(constraint).upper()
                if normalized not in ("UNIQUE", "PRIMARY KEY"):
                    raise ValueError(
                        f"Unknown constraint '{constraint}' for column '{column}'."
                    )
                self.set_column_constraint(column, normalized)

        for column, suffix in self.units.items():
            try:
                column_index = self._column_index(column)
            except ColumnError as error:
                raise ValueError(
                    f"Unit metadata refers to unknown column '{column}'."
                ) from error
            if self.columns[column_index][1] not in (int, float):
                raise ValueError(
                    f"Column '{column}' must use int or float to have a unit."
                )
            if not isinstance(suffix, str) or not suffix:
                raise ValueError(f"Unit for column '{column}' must be non-empty text.")
        
    
    def insert(self, row):
        if len(row) != len(self.columns):
            raise ColumnError("Row does not match table columns.")
        for i, value in enumerate(row):
            column_type = self.columns[i][1]
            if value is not None and not isinstance(value, column_type):
                raise TypeMismatchError(f"Expected type {self.columns[i][1].__name__} for column '{self.columns[i][0]}', got {type(value).__name__}.")
            if (
                value is not None
                and column_type is int
                and not MIN_INTEGER_VALUE <= value <= MAX_INTEGER_VALUE
            ):
                raise ValueError(
                    f"Column '{self.columns[i][0]}' must fit in the "
                    "signed 64-bit integer range."
                )
            if (
                value is not None
                and column_type is float
                and not math.isfinite(value)
            ):
                raise ValueError(
                    f"Column '{self.columns[i][0]}' must contain finite values."
                )
        candidate_rows = [list(existing) for existing in self.rows] + [list(row)]
        self._validate_constraints(candidate_rows)
        self.rows.append(row)

    def set_column_constraint(self, column, constraint):
        column_index = self.get_column_index(column)
        constraint = constraint.upper()
        if constraint not in ("UNIQUE", "PRIMARY KEY"):
            raise ValueError(
                f"Unknown constraint '{constraint}' for column '{column}'."
            )
        if constraint == "PRIMARY KEY":
            existing = [
                name for name, value in self.constraints.items()
                if value == "PRIMARY KEY" and name != column
            ]
            if existing:
                raise ValueError("A table can have only one PRIMARY KEY.")
        self.constraints[column] = constraint
        self._validate_constraints(self.rows)

    def _validate_constraints(self, rows):
        for column_name, constraint in self.constraints.items():
            column_index = self.get_column_index(column_name)
            seen = set()
            for row in rows:
                value = row[column_index]
                if constraint == "PRIMARY KEY" and value is None:
                    raise ValueError(
                        f"Primary key column '{column_name}' cannot be NULL."
                    )
                if value is None:
                    continue
                if value in seen:
                    raise ValueError(
                        f"Duplicate value for {constraint} column "
                        f"'{column_name}': '{value}'."
                    )
                seen.add(value)
        
        

    def add_column(self, column_name, column_type, unit=None):
        if not isinstance(column_name, str) or not column_name:
            raise ValueError("Column name must be non-empty text.")
        if any(name == column_name for name, _ in self.columns):
            raise ColumnError(f"Column '{column_name}' already exists.")
        if column_type not in TYPES.values():
            raise ValueError(f"Unsupported column type: {column_type!r}.")
        if unit is not None:
            if column_type not in (int, float):
                raise ValueError(
                    f"Column '{column_name}' must use int or float to have a unit."
                )
            if not isinstance(unit, str) or not unit:
                raise ValueError(
                    f"Unit for column '{column_name}' must be non-empty text."
                )

        new_rows = [list(row) + [None] for row in self.rows]
        self.columns.append((column_name, column_type))
        if unit is not None:
            self.units[column_name] = unit
        self.rows[:] = new_rows


    def select(self, *columns, condition=None):
        if not columns and condition is None:
            return self.rows

        matching_rows, _ = self.select_with_row_numbers(
            *columns, condition=condition
        )
        return matching_rows

    def select_with_row_numbers(self, *columns, condition=None):
        selected_indices = (
            [self.get_column_index(column) for column in columns]
            if columns
            else list(range(len(self.columns)))
        )
        indexed_rows = [
            (row_number, row)
            for row_number, row in enumerate(self.rows, start=1)
            if condition is None or condition(self._as_dict(row))
        ]
        rows = [
            [row[index] for index in selected_indices]
            for _, row in indexed_rows
        ]
        row_numbers = [row_number for row_number, _ in indexed_rows]
        return rows, row_numbers

    def sort_with_row_numbers(self, column, descending=False):
        column_index = self.get_column_index(column)
        indexed_rows = list(enumerate(self.rows, start=1))
        non_null_rows = [
            (row_number, row)
            for row_number, row in indexed_rows
            if row[column_index] is not None
        ]
        null_rows = [
            (row_number, row)
            for row_number, row in indexed_rows
            if row[column_index] is None
        ]

        def sort_key(indexed_row):
            value = indexed_row[1][column_index]
            if isinstance(value, str):
                return text_sort_key(value)
            return value

        sorted_rows = sorted(
            non_null_rows, key=sort_key, reverse=descending
        ) + null_rows
        return (
            [row for _, row in sorted_rows],
            [row_number for row_number, _ in sorted_rows],
        )

    def sort_rows(self, column, descending=False):
        sorted_rows, _ = self.sort_with_row_numbers(column, descending)
        self.rows[:] = sorted_rows
        return len(self.rows)

    def get_row(self, index):
        if not 1 <= index <= len(self.rows):
            raise ValueError(f"Row {index} does not exist.")
        return self.rows[index - 1][:]

    def get_column(self, column):
        column_index = self.get_column_index(column)
        return [row[column_index] for row in self.rows]

    def get_cell(self, row_index, column):
        row = self.get_row(row_index)
        return row[self.get_column_index(column)]

    def get_cell_by_address(self, address):
        row_number, column_index = self.get_cell_coordinates(address)
        row = self.get_row(row_number)
        return row[column_index]

    def get_cell_coordinates(self, address):
        if not isinstance(address, str):
            raise ValueError("Cell address must be text, such as A1.")

        match = re.fullmatch(r"([A-Za-z]+)([1-9][0-9]*)", address)
        if match is None:
            raise ValueError(
                f"Invalid cell address '{address}'. "
                "Use a column letter and row number, such as A1."
            )

        column_label, row_text = match.groups()
        return int(row_text), self._column_index_from_label(column_label)

    def _column_index_from_label(self, column_label):
        if not isinstance(column_label, str) or not re.fullmatch(
            r"[A-Za-z]+", column_label
        ):
            raise ColumnError(f"Invalid column label '{column_label}'.")

        column_index = 0
        for letter in column_label.upper():
            column_index = column_index * 26 + ord(letter) - ord("A") + 1
        column_index -= 1

        if column_index >= len(self.columns):
            raise ColumnError(f"Column '{column_label.upper()}' does not exist.")

        return column_index

    def _column_index(self, column):
        for index, (column_name, _) in enumerate(self.columns):
            if column_name == column:
                return index
        raise ColumnError(f"Column '{column}' does not exist.")

    def get_column_index(self, column):
        try:
            return self._column_index(column)
        except ColumnError:
            return self._column_index_from_label(column)
    
    
    
    
    def delete(self, condition=None, index=None):
        if (condition is None) == (index is None):
            raise ValueError("Provide either a condition or an index, not both")

        if index is not None:
            if not 1 <= index <= len(self.rows):
                raise ValueError(f"Row {index} does not exist.")
            del self.rows[index - 1]
            return 1

        original_count = len(self.rows)
        self.rows = [row for row in self.rows if not condition(self._as_dict(row))]
        return original_count - len(self.rows)
    
    def delete_cell(self, row_index, column):
        row = self.get_row(row_index)
        column_index = self.get_column_index(column)
        row[column_index] = None
        self.rows[row_index - 1] = row
        return 1

    def delete_cell_by_address(self, address):
        row_number, column_index = self.get_cell_coordinates(address)
        row = self.get_row(row_number)
        row[column_index] = None
        self.rows[row_number - 1] = row
        return 1

    def delete_columns(self, *columns):
        if not columns:
            raise ValueError("Provide at least one column to delete.")

        column_indices = {
            self.get_column_index(column) for column in columns
        }

        if len(column_indices) == len(self.columns):
            raise ValueError("Cannot delete all columns from a table.")

        remaining_indices = [
            index
            for index in range(len(self.columns))
            if index not in column_indices
        ]
        self.columns = [self.columns[index] for index in remaining_indices]
        self.rows = [
            [row[index] for index in remaining_indices]
            for row in self.rows
        ]

        remaining_columns = {name for name, _ in self.columns}
        self.units = {
            column: suffix
            for column, suffix in self.units.items()
            if column in remaining_columns
        }
        self.constraints = {
            column: constraint
            for column, constraint in self.constraints.items()
            if column in remaining_columns
        }
        return len(column_indices)

    def update_cell(self, row_index, column, value):
        column_index = self.get_column_index(column)
        return self._apply_cell_updates([(row_index, column_index, value)])

    def update_cell_by_address(self, address, value):
        row_number, column_index = self.get_cell_coordinates(address)
        return self._apply_cell_updates([(row_number, column_index, value)])

    def update_row(self, row_index, values):
        if len(values) != len(self.columns):
            raise ColumnError(
                f"Expected {len(self.columns)} values, got {len(values)}."
            )
        return self._apply_cell_updates([
            (row_index, column_index, value)
            for column_index, value in enumerate(values)
        ])

    def update_column(self, column, value):
        column_index = self.get_column_index(column)
        self._validate_updated_value(column_index, value)
        return self._apply_cell_updates([
            (row_number, column_index, value)
            for row_number in range(1, len(self.rows) + 1)
        ])

    def get_range_coordinates(self, start_address, end_address):
        start_row, start_column = self.get_cell_coordinates(start_address)
        end_row, end_column = self.get_cell_coordinates(end_address)
        first_row, last_row = sorted((start_row, end_row))
        first_column, last_column = sorted((start_column, end_column))
        self.get_row(last_row)
        return [
            (row_number, column_index)
            for row_number in range(first_row, last_row + 1)
            for column_index in range(first_column, last_column + 1)
        ]

    def update_range(self, start_address, end_address, values):
        coordinates = self.get_range_coordinates(start_address, end_address)
        if len(values) != len(coordinates):
            raise ValueError(
                f"Expected {len(coordinates)} values for this range, "
                f"got {len(values)}."
            )
        return self._apply_cell_updates([
            (row_number, column_index, value)
            for (row_number, column_index), value in zip(coordinates, values)
        ])

    def _apply_cell_updates(self, updates):
        updates = list(updates)
        staged_rows = {}
        original_rows = [list(row) for row in self.rows]

        for row_number, column_index, value in updates:
            if not 1 <= row_number <= len(self.rows):
                raise ValueError(f"Row {row_number} does not exist.")
            if not 0 <= column_index < len(self.columns):
                raise ColumnError(f"Column index {column_index} does not exist.")
            self._validate_updated_value(column_index, value)
            row_index = row_number - 1
            row = staged_rows.setdefault(
                row_index, list(self.rows[row_index])
            )
            row[column_index] = value

        for row_index, row in staged_rows.items():
            self.rows[row_index] = row
        try:
            self._validate_constraints(self.rows)
        except (ValueError, ColumnError):
            for row_index, row in staged_rows.items():
                self.rows[row_index] = list(original_rows[row_index])
            raise
        return len(updates)

    def _validate_updated_value(self, column_index, value):
        if value is not None and not isinstance(
            value, self.columns[column_index][1]
        ):
            expected_type = self.columns[column_index][1]
            raise TypeMismatchError(
                f"Expected type {expected_type.__name__} for column "
                f"'{self.columns[column_index][0]}', got "
                f"{type(value).__name__}."
            )
        if (
            value is not None
            and self.columns[column_index][1] is int
            and not MIN_INTEGER_VALUE <= value <= MAX_INTEGER_VALUE
        ):
            raise ValueError(
                f"Column '{self.columns[column_index][0]}' must fit in the "
                "signed 64-bit integer range."
            )
        if (
            value is not None
            and self.columns[column_index][1] is float
            and not math.isfinite(value)
        ):
            raise ValueError(
                f"Column '{self.columns[column_index][0]}' must contain "
                "finite values."
            )
    
    
    def display_custom(self, column_names, rows, row_numbers=None):
        rows = [list(row) for row in rows]
        if row_numbers is None:
            row_numbers = list(range(1, len(rows) + 1))
        if len(row_numbers) != len(rows):
            raise ValueError("Row numbers must match the displayed rows.")

        def output_type(index):
            values = [
                row[index]
                for row in rows
                if row[index] is not None
            ]
            if not values:
                return str
            value = values[0]
            if isinstance(value, bool):
                return bool
            if isinstance(value, int):
                return int
            if isinstance(value, float):
                return float
            return str

        result = TableDisplay(
            table_name=self.name,
            columns=tuple(
                DisplayColumn(
                    index=index,
                    label=self._column_label(index),
                    name=name,
                    column_type=output_type(index),
                )
                for index, name in enumerate(column_names)
            ),
            rows=tuple(tuple(row) for row in rows),
            row_numbers=tuple(row_numbers),
        )

        headers = list(column_names)
        if not rows:
            print(f"Table: {self.name}")
            print("0 row(s)")
            return result

        text_rows = [
            ["NULL" if value is None else str(value) for value in row]
            for row in rows
        ]
        widths = [len(header) for header in headers]
        for row in text_rows:
            for index, value in enumerate(row):
                widths[index] = max(widths[index], len(value))

        print(f"Table: {self.name}")
        print("+" + "+".join("-" * (width + 2) for width in widths) + "+")
        print("| " + " | ".join(
            header.ljust(width)
            for header, width in zip(headers, widths)
        ) + " |")
        print("+" + "+".join("-" * (width + 2) for width in widths) + "+")
        for text_row in text_rows:
            print("| " + " | ".join(
                value.ljust(width)
                for value, width in zip(text_row, widths)
            ) + " |")
        print("+" + "+".join("-" * (width + 2) for width in widths) + "+")
        print(f"{len(rows)} row(s)")
        return result

   
    def display(
        self, rows=None, columns=None, row_numbers=None, column_indices=None
    ):
        has_selected_rows = rows is not None
        rows = self.rows if rows is None else rows
        if row_numbers is None:
            row_numbers = list(range(1, len(rows) + 1))
        elif len(row_numbers) != len(rows):
            raise ValueError("Row numbers must match the displayed rows.")

        expected_column_count = (
            len(self.columns) if columns is None else len(columns)
        )
        if column_indices is None:
            column_indices = (
                list(range(len(self.columns)))
                if columns is None
                else [self.get_column_index(column) for column in columns]
            )
        elif len(column_indices) != expected_column_count:
            raise ValueError("Column indices must match the displayed columns.")
        column_names = [
            self.columns[index][0] for index in column_indices
        ]
        result = TableDisplay(
            table_name=self.name,
            columns=tuple(
                DisplayColumn(
                    index=index,
                    label=self._column_label(index),
                    name=column,
                    column_type=self.columns[index][1],
                    unit=self.units.get(column),
                )
                for column, index in zip(column_names, column_indices)
            ),
            rows=tuple(tuple(row) for row in rows),
            row_numbers=tuple(row_numbers),
        )
        headers = [
            f"{column}({self.units[column]})" if column in self.units else column
            for column in column_names
        ]
        if rows:
            text_rows = [
                [
                    "NULL"
                    if value is None
                    else f"{value}{self.units.get(column, '')}"
                    for column, value in zip(column_names, row)
                ]
                for row in rows
            ]
            
            widths = [len(h) for h in headers]
            column_labels = [
                self._column_label(index) for index in column_indices
            ]
            widths = [
                max(width, len(label))
                for width, label in zip(widths, column_labels)
            ]
            for row in text_rows:
                for i, cell in enumerate(row):
                    widths[i] = max(widths[i], len(cell))

            row_number_width = max(
                len("#"),
                max(len(str(number)) for number in row_numbers),
            )
            separator = (
                "+"
                + "-" * (row_number_width + 2)
                + "+"
                + "+".join("-" * (w + 2) for w in widths)
                + "+"
            )

            def format_row(
                cells, row_number="", originals=None, centered=False
            ):
                padded = []
                for i, (cell, w) in enumerate(zip(cells, widths)):
                    is_number = (
                        originals is not None
                        and isinstance(originals[i], (int, float))
                        and not isinstance(originals[i], bool)
                    )
                    if centered:
                        padded.append(cell.center(w))
                    else:
                        padded.append(cell.rjust(w) if is_number else cell.ljust(w))
                return (
                    f"| {str(row_number).rjust(row_number_width)} | "
                    + " | ".join(padded)
                    + " |"
                )

            
            print(f"Table: {self.name}")
            print(separator)
            print(format_row(column_labels, centered=True))
            print(separator)
            print(format_row(headers, row_number="#"))
            print(separator)
            for row_number, text_row, original_row in zip(
                row_numbers, text_rows, rows
            ):
                print(format_row(text_row, row_number, original_row))
            print(separator)
            print(f"{len(rows)} row(s)")
        
        else:
            if has_selected_rows:
                print(f"No rows found in table '{self.name}'.")
            else:
                print(f"Table '{self.name}' is empty. No rows found.")
        return result

    @staticmethod
    def _column_label(index):
        label = ""
        column_number = index + 1
        while column_number:
            column_number, remainder = divmod(column_number - 1, 26)
            label = chr(ord("A") + remainder) + label
        return label
            
            
    def _as_dict(self, row):
        return {name: value for (name, _), value in zip(self.columns, row)}
    
    def to_dict(self):
        data = {
            "columns": [[name, TYPE_NAMES[col_type]] for name, col_type in self.columns],
            "rows": [list(row) for row in self.rows],
        }
        if self.units:
            data["units"] = dict(self.units)
        if self.constraints:
            data["constraints"] = dict(self.constraints)
        return data
        
    @classmethod
    def from_dict(cls, name, data):
        if not isinstance(data, dict):
            raise ValueError("Table data must be an object.")

        columns_data = data.get("columns")
        if not isinstance(columns_data, list) or not columns_data:
            raise ValueError("Table columns must be a non-empty list.")

        columns = []
        for column_data in columns_data:
            if not isinstance(column_data, list) or len(column_data) != 2:
                raise ValueError("Each column must contain a name and type.")
            col_name, type_name = column_data
            if not isinstance(col_name, str) or not col_name:
                raise ValueError("Column names must be non-empty text.")
            if not isinstance(type_name, str) or type_name not in TYPES:
                raise ValueError(f"Unknown column type: {type_name!r}.")
            columns.append((col_name, TYPES[type_name]))
        if len({column_name for column_name, _ in columns}) != len(columns):
            raise ValueError("Column names must be unique.")

        table = cls(
            name,
            columns,
            data.get("units"),
            data.get("constraints"),
        )
        rows = data.get("rows")
        if not isinstance(rows, list):
            raise ValueError("Table rows must be a list.")

        for row_number, row in enumerate(rows, start=1):
            if not isinstance(row, list) or len(row) != len(columns):
                raise ValueError(
                    f"Row {row_number} must contain exactly "
                    f"{len(columns)} values."
                )
            for (column_name, column_type), value in zip(columns, row):
                if value is None:
                    continue
                if type(value) is not column_type:
                    raise ValueError(
                        f"Invalid value in row {row_number}, column "
                        f"'{column_name}': expected {column_type.__name__} "
                        f"or NULL."
                    )
                if (
                    column_type is int
                    and not MIN_INTEGER_VALUE <= value <= MAX_INTEGER_VALUE
                ):
                    raise ValueError(
                        f"Invalid integer in row {row_number}, column "
                        f"'{column_name}': value is outside the signed "
                        "64-bit range."
                    )
                if column_type is float and not math.isfinite(value):
                    raise ValueError(
                        f"Invalid non-finite value in row {row_number}, "
                        f"column '{column_name}'."
                    )
        table.rows = [list(row) for row in rows]
        table._validate_constraints(table.rows)
        return table
        