from errors import TableNotFoundError, TableExistsError, ColumnError, TypeMismatchError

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

    def delete(self, condition):
        original_count = len(self.rows)
        self.rows = [row for row in self.rows if not condition(row)]
        deleted_count = original_count - len(self.rows)
        return deleted_count