# SELECT and Data Access: Learner Notes

## What changed

`SELECT` can now display:

- The full table.
- One or more columns from every row.
- Every row matching a condition.
- One complete row by its row number.
- One cell by its row number and column name.

These are read operations: they display data but do not change or delete it.
`DELETE` is still the command that removes rows.

## Try it

Create a table and add a few users:

```text
CREATE users id:int name:str salary:int
INSERT users 1 John 2500, 2 Mia 3500, 3 John 4200
```

Display the entire table:

```text
SELECT users
```

Display one or more columns for every row:

```text
SELECT users WHERE name
SELECT users WHERE name salary
```

Here, `WHERE` followed by just column names means “show these columns.” This
form follows the requested command pattern. Column names must be separated by
spaces.

Display all columns for every row that satisfies a condition:

```text
SELECT users WHERE name = John
SELECT users WHERE salary > 3000
```

The condition is compared using the column's type. For example, `salary` is an
integer column, so the text `3000` from the command is converted to an integer
before comparison. If several rows match, all of them are displayed.

Supported operators are `=`, `!=`, `>`, `<`, `>=`, and `<=`.

Display one complete row or one cell:

```text
SELECT users ROW 2
SELECT users CELL 2 salary
```

Row positions start at 1. `CELL` takes the row position first and the column
name second. In this example, it displays the salary in the second row.

## The Python methods behind access

The `Table` class provides methods that can also be used directly by Python
code:

```python
table.select()                                  # all rows
table.select("name", "salary")                  # only those columns
table.select(condition=lambda row: row["salary"] > 3000)  # matching rows
table.get_row(2)                                # one row (positions start at 1)
table.get_column("name")                        # values from one column
table.get_cell(2, "salary")                     # one value
```

`select()` can combine a list of columns with a condition. Its condition gets
each row as a dictionary keyed by column names. For example:

```python
table.select(
    "name",
    "salary",
    condition=lambda row: row["salary"] > 3000,
)
```

Unknown column names raise a `ColumnError`. A row number outside the table
raises a `ValueError`. The row returned by `get_row()` is a copy, so changing
that returned list does not change the stored table row.

## How command selection works

`cmd_select()` reads the words after `SELECT` and decides which access operation
is requested. For a condition, it uses the same condition builder as `DELETE`
to convert the input value and compare it with each row. The key difference is
that `SELECT` passes matching rows to the display method, while `DELETE`
removes them.

The table display method accepts optional rows and column headings. That lets
the same aligned output format show a full table, a projection, a filtered
result, a single row, or a single cell.

## Current boundary

This is a small command language, not full SQL. In particular:

- The filtered form displays all columns. It does not yet combine a condition
  with a separate list of projected columns.
- It supports one condition at a time; `AND`, `OR`, and joins are not
  implemented.
- `ORDER BY` sorts the full displayed table; it cannot yet be combined with a
  filter or column projection.
- `ROW` and `CELL` use the current 1-based position, not a permanent row ID.

These features can be explored later as the project grows.
