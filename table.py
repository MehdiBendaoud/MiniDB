from errors import TableNotFoundError, TableExistsError, ColumnError, TypeMismatchError



TYPES = {"int": int, "str": str, "float": float, "bool": bool}
TYPE_NAMES = {t: name for name, t in TYPES.items()}

class Table:
    def __init__(self, name, columns):
        self.name = name
        self.columns = columns
        self.rows = []
        
    
    def insert(self, row):
        if len(row) != len(self.columns):
            raise ColumnError("Row does not match table columns.")
        for i, value in enumerate(row):
            if not isinstance(value, self.columns[i][1]):
                raise TypeMismatchError(f"Expected type {self.columns[i][1].__name__} for column '{self.columns[i][0]}', got {type(value).__name__}.")
        self.rows.append(row)
        
        

    def select(self, *columns):
        if not columns:
            return self.rows
        selected_indices = []
        for col in columns:
            for i, (col_name, _) in enumerate(self.columns):
                if col_name == col:
                    selected_indices.append(i)
                    break
            else:
                raise ColumnError(f"Column '{col}' does not exist.")
        return [[row[i] for i in selected_indices] for row in self.rows]
    
    
    
    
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
    
    
    
   
    def display(self):
        if self.rows:
            headers = [column[0] for column in self.columns]
            text_rows = [[str(v) for v in row] for row in self.rows]
            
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
            for text_row, original_row in zip(text_rows, self.rows):
                print(format_row(text_row, original_row))
            print(separator)
            print(f"{len(self.rows)} row(s)")
        
        else:
            print(f"Table '{self.name}' is empty. No rows found.")
            
            
    def _as_dict(self, row):
        return {name: value for (name, _), value in zip(self.columns, row)}
    
    def to_dict(self):
        return {
            "columns": [[name, TYPE_NAMES[col_type]] for name, col_type in self.columns],
            "rows": [list(row) for row in self.rows],
        }
        
    @classmethod
    def from_dict(cls, name, data):
        columns = [(col_name, TYPES[type_name]) for col_name, type_name in data["columns"]]
        table = cls(name, columns)
        table.rows = data["rows"]
        return table
        