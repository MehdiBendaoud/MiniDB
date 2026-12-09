# MiniDB New Features: Learner Notes

This note explains the six features added after the original desktop and
terminal bug fixes. The core behavior stays in `database.py`, `table.py`,
`commands.py`, `config.py`, and `storage.py`; PySide6 code stays in `gui/`.

## A. CSV export and import

Use the terminal or desktop command box:

```text
EXPORT students
EXPORT "sales archive" "sales export"
IMPORT students.csv
IMPORT "new students.csv" "student archive"
```

`EXPORT` writes a header row containing the table column names. `csv.writer`
adds quotes automatically when a value contains a comma, quote, newline, or
delimiter. `NULL` is written as an empty cell.

`IMPORT` reads the header and each row with `csv.reader`. An existing table
must have the same column names in the same order. Empty cells become `NULL`.
For a new table, the importer detects `bool`, `int`, `float`, or `str` from
the non-empty values. The existing `convert_value` rules perform the final
conversion, so bad values, non-finite floats, and integers outside the signed
64-bit range are rejected before a row is inserted.

## B. Undo and redo

```text
UNDO
REDO
```

`Database` keeps separate undo and redo lists. Each mutation command records
the result of `db.to_dict()` before and after the command. The command
executor adds at most 50 snapshots to the undo list and clears redo whenever
a new mutation succeeds.

Undo replaces the database's tables and name from the previous snapshot.
Redo preserves the reverse change. In the GUI, `Ctrl+Z` runs `UNDO` and
`Ctrl+Y` runs `REDO`.

Undo and redo cover table-changing commands including CREATE, ALTER, INSERT,
UPDATE, DELETE, DROP, SORT, IMPORT, and LOAD. No change is added when a command
fails or produces no state change.

## C. Double-click editing

Run a table in the desktop results grid:

```text
SELECT users
```

Then double-click a result cell. The GUI asks for a replacement value and
constructs an existing `UPDATE <table> CELL <row> <column> <value>` command.
This means the GUI does not duplicate value conversion or type validation:
the core `UPDATE` implementation remains responsible for it.

After a successful edit, the same `SELECT` command is rerun to refresh the
grid. The database dirty state is recalculated, so the window title and status
bar show whether the edit is unsaved. Enter `NULL` to clear a cell.

## D. PRIMARY KEY and UNIQUE

Constraints follow column definitions:

```text
CREATE users id:int PRIMARY KEY name:str UNIQUE
ALTER users ADD COLUMN email:str UNIQUE
```

The table stores constraints alongside units and columns. Constraint metadata
is included in `to_dict()` and `Table.from_dict()`. A database JSON file from
before constraints was added has no `constraints` key and still loads with an
empty constraint dictionary.

`UNIQUE`:

- Allows multiple `NULL` values.
- Rejects duplicate non-NULL values.
- Applies to inserted and updated rows.

`PRIMARY KEY`:

- Rejects both duplicate values and `NULL`.
- A table may have only one primary key.

Constraint validation is staged with row updates. If an UPDATE would create a
duplicate or violate a primary key, the original rows are restored and no
partial update remains.

## E. COUNT, SUM, AVG, MIN, MAX, and GROUP BY

Examples:

```text
SELECT sales COUNT(*)
SELECT sales COUNT(amount)
SELECT sales SUM(amount)
SELECT sales AVG(amount)
SELECT sales MIN(amount)
SELECT sales MAX(amount)
SELECT sales COUNT(*) GROUP BY category
SELECT sales SUM(amount) WHERE category = food
```

Aggregate expressions are parsed in `commands.py`. Rows may first be filtered
by the existing typed `WHERE` condition logic. `COUNT(*)` counts all filtered
rows. Column aggregates ignore `NULL` values.

`SUM` and `AVG` require an int or float column. `SUM` and `AVG` return `NULL`
when no non-NULL values exist. `MIN` and `MAX` can operate on supported text
and numeric values and also return `NULL` for an empty or all-NULL input.

`GROUP BY` separates filtered rows by one or more column values. One output
row is built per distinct group; aggregate expressions are calculated from
that group's rows. Aggregate values are returned through `TableDisplay`, so
they appear in both the terminal and desktop result grid.

## F. Scrollbars and desktop documentation

`gui/themes.py` now defines vertical and horizontal `QScrollBar` styles for
both light and dark themes. Scrollbar handles use theme border and muted
colors, and scrollbar arrows are removed from the layout.

The README includes terminal and desktop startup commands and a screenshot
placeholder. The desktop can be started with:

```text
python app.py
```

## Try all features together

```text
CREATE sales id:int PRIMARY KEY category:str UNIQUE amount:int
INSERT sales 1 food 100, 2 books 50, 3 food NULL
SELECT sales COUNT(*) GROUP BY category
EXPORT sales sales_backup
UNDO
REDO
HELP EXPORT
HELP IMPORT
HELP UNDO
HELP SELECT
```

Run the suite from the project directory:

```text
python -m unittest discover -s tests -v
```
