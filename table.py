from errors import ColumnError, TypeMismatchError
from config import TYPE_NAMES, TYPES



class Table:
    def __init__(self, name, columns, units=None):
        self.name = name
        self.columns = columns
        if units is not None and not isinstance(units, dict):
            raise TypeError("Column units must be a dictionary.")
        self.units = {} if units is None else dict(units)
        self.rows = []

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
            if not isinstance(value, self.columns[i][1]):
                raise TypeMismatchError(f"Expected type {self.columns[i][1].__name__} for column '{self.columns[i][0]}', got {type(value).__name__}.")
        self.rows.append(row)
        
        

    def select(self, *columns, condition=None):
        if not columns and condition is None:
            return self.rows

        selected_indices = (
            [self._column_index(column) for column in columns]
            if columns
            else list(range(len(self.columns)))
        )
        matching_rows = [
            row for row in self.rows
            if condition is None or condition(self._as_dict(row))
        ]
        return [[row[i] for i in selected_indices] for row in matching_rows]

    def get_row(self, index):
        if not 1 <= index <= len(self.rows):
            raise ValueError(f"Row {index} does not exist.")
        return self.rows[index - 1][:]

    def get_column(self, column):
        column_index = self._column_index(column)
        return [row[column_index] for row in self.rows]

    def get_cell(self, row_index, column):
        row = self.get_row(row_index)
        return row[self._column_index(column)]

    def _column_index(self, column):
        for index, (column_name, _) in enumerate(self.columns):
            if column_name == column:
                return index
        raise ColumnError(f"Column '{column}' does not exist.")
    
    
    
    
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
    
    
    
   
    def display(self, rows=None, columns=None):
        has_selected_rows = rows is not None
        rows = self.rows if rows is None else rows
        column_names = (
            [column[0] for column in self.columns]
            if columns is None
            else list(columns)
        )
        headers = [
            f"{column}({self.units[column]})" if column in self.units else column
            for column in column_names
        ]
        if rows:
            text_rows = [
                [
                    f"{value}{self.units.get(column, '')}"
                    for column, value in zip(column_names, row)
                ]
                for row in rows
            ]
            
            widths = [len(h) for h in headers]
            for row in text_rows:
                for i, cell in enumerate(row):
                    widths[i] = max(widths[i], len(cell))
                    
            separator = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
            
            def format_row(cells, originals=None):
                padded = []
                for i, (cell, w) in enumerate(zip(cells, widths)):
                    is_number = (
                        originals is not None
                        and isinstance(originals[i], (int, float))
                        and not isinstance(originals[i], bool)
                    )
                    padded.append(cell.rjust(w) if is_number else cell.ljust(w))
                return "| " + " | ".join(padded) + " |"

            
            print(f"Table: {self.name}")
            print(separator)
            print(format_row(headers))
            print(separator)
            for text_row, original_row in zip(text_rows, rows):
                print(format_row(text_row, original_row))
            print(separator)
            print(f"{len(rows)} row(s)")
        
        else:
            if has_selected_rows:
                print(f"No rows found in table '{self.name}'.")
            else:
                print(f"Table '{self.name}' is empty. No rows found.")
            
            
    def _as_dict(self, row):
        return {name: value for (name, _), value in zip(self.columns, row)}
    
    def to_dict(self):
        data = {
            "columns": [[name, TYPE_NAMES[col_type]] for name, col_type in self.columns],
            "rows": [list(row) for row in self.rows],
        }
        if self.units:
            data["units"] = dict(self.units)
        return data
        
    @classmethod
    def from_dict(cls, name, data):
        columns = [(col_name, TYPES[type_name]) for col_name, type_name in data["columns"]]
        table = cls(name, columns, data.get("units"))
        table.rows = data["rows"]
        return table
        