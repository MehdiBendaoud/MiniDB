# MiniDB

MiniDB is a small command-line database project I am building as a second-year
computer science student. I made it to practise Python, problem-solving, and
writing commands that work with structured data.

It is a learning project and is **not finished**. It is not intended to replace
a production database. The current version lets you create tables, add and
inspect rows, delete data, and save or load a database using a JSON file.

## What it can do

- Create databases and tables with named, typed columns.
- Add columns to existing tables.
- Store multiple rows in each table.
- Insert one row or several comma-separated rows in one command.
- Update a cell, row, column, or rectangular cell range.
- Display numeric values with optional per-column suffixes such as `$` or `%`.
- Display a table's rows in a readable, aligned format.
- Sort the displayed result or reorder a table's stored rows by a column.
- Delete a row by its displayed row number, or delete rows matching a condition.
- Save the complete database to a JSON file and load it later.
- Create a `.bak` copy of an existing save file when saving over it.
- Show command help in the program.
- Report common command, table, column, type, and file errors.

## Requirements

- Python 3
- No third-party packages are currently required; the project uses Python's
  standard library.

## Run the program

Open a terminal in the project folder and run:

```text
python main.py
```

At startup, enter a database file name, with or without the `.json` extension.
MiniDB loads that file if it exists in `databases/`; otherwise, it creates and
saves a new empty database there before opening the command prompt. The folder
is created automatically. If you choose `minidb` and the older root-level
`minidb.json` exists, MiniDB imports it into `databases/minidb.json`.

Use `EXIT` to leave the command prompt.

## Commands

Commands are not case-sensitive. Values in `INSERT` follow the table's column
order. Use quotes around text containing spaces. In the examples below, `>`
stands for the `minidb>` prompt; do not type the prompt itself.

### `CREATE` — make a table

Give the table a name and at least one column. Each column is written as
`column_name:type`. For an integer or float column, you can optionally add a
display suffix in parentheses before the type:

```text
CREATE students id:int name:str age:int
CREATE payroll name:str salary($):float bonus(%):int
```

Supported column types:

| Type | Python value |
| --- | --- |
| `int` | Integer |
| `str` | Text |
| `float` | Decimal number |
| `bool` | Boolean |

Table and column names must be unique within their database or table. Creating
a table or column with a duplicate name reports an error. Units can only be
used with `int` and `float` columns. They are formatting metadata, not part of
the column name or stored value.
Boolean values entered through `INSERT`, `UPDATE`, or `WHERE` accept
`true`/`false` and `1`/`0`, ignoring case. Float values must be finite; `NaN`
and infinity are rejected.

### `ALTER` — add a column to a table

Add a new typed column after creating a table:

```text
ALTER students ADD COLUMN email:str
ALTER payroll ADD COLUMN bonus(%):int
```

Existing rows receive `NULL` in the new column. Use `UPDATE` to fill those
values. New `INSERT` commands must include a value for every column. Unit
suffixes follow the same rules as in `CREATE`.

### `INSERT` — add rows

Provide one value for every column, in the same order used by `CREATE`:

```text
INSERT students 1 Ali 20
```

Add several rows by separating each row with a comma:

```text
INSERT users john 25 1001, mia 22 1002, michal 24 1003
```

Quoted text can contain spaces or commas:

```text
INSERT students 4 "Mohamed Amine" 21
INSERT students 5 "Smith, Alex" 23
INSERT punctuation ","
```

MiniDB checks the value count and converts each value to its column's type
before adding the rows. For a column with a display suffix, enter only the
number; do not type the suffix:

```text
CREATE payroll name:str salary($):float bonus(%):int
INSERT payroll John 3000 40
SELECT payroll
```

The table displays `3000.0$` and `40%`, while keeping the values numeric.
Conditions use the plain number too:

```text
SELECT payroll WHERE salary > 3000
```

Unit metadata is saved with the table and restored by `LOAD`.

### `UPDATE` — change existing values

`UPDATE` preserves the table's row and column structure. A single cell is
addressed with its column letter and row number:

```text
UPDATE users CELL B2 Mia
```

Replace a complete row by supplying one value per column, in table order. Use
one `NULL` to clear every cell in that row:

```text
UPDATE users ROW 2 2 Mia 31
UPDATE users ROW 2 NULL
```

Set every cell in a column to one value, using its spreadsheet letter or
column name:

```text
UPDATE users COLUMN age 30
UPDATE users COLUMN B NULL
```

Update a rectangular range with one repeated value, or give one value per cell
in row-major order (left-to-right, then top-to-bottom). Range endpoints are
inclusive:

```text
UPDATE users RANGE B2:C3 NULL
UPDATE users RANGE A1:B2 3 Ali 4 Sara
```

Values are converted to the destination column's type before anything changes.
If any conversion or target is invalid, the command leaves the table unchanged.
Use `NULL` (case-insensitive) to clear a cell; it is displayed as `NULL`.
`NULL` is a reserved update value, so it cannot be entered as literal text
through `UPDATE`.

### `SELECT` — display a table

Display every column and row:

```text
SELECT students
```

Display one or more columns for every row:

```text
SELECT users WHERE name
SELECT users WHERE name salary
```

In this column-selection form, `WHERE` is followed only by column names. To
filter rows, add a comparison operator and a value. Every matching row is
displayed with all of its columns; multiple rows can match:

```text
SELECT users WHERE name = John
SELECT users WHERE salary > 3000
```

Sort the displayed rows by any column. `ASC` (ascending) is the default;
`DESC` sorts in reverse order. Numeric columns sort by numeric value, text
columns alphabetically ignoring case and accents, and `NULL` values appear
last. Sorting changes only the display order: it does not rearrange stored
rows, and displayed row numbers continue to refer to their original positions.

```text
SELECT payroll ORDER BY salary
SELECT payroll ORDER BY salary DESC
SELECT students ORDER BY name ASC
```

Access a complete row by its 1-based position. For a single cell, use a
spreadsheet-style address: columns are labeled `A`, `B`, `C`, and so on, and
rows start at `1` (the first table column is `A`). After `Z`, column labels
continue as `AA`, `AB`, etc.:

```text
SELECT users ROW 2
SELECT users CELL B2
```

Displayed tables show the letter above each column name and the row number at
the left. For example, `B2` means the value in the second row under the `B`
column. Filtered results keep their original table row numbers.

```text
+---+----+------+
|   | A  |  B   |
+---+----+------+
| # | id | name |
+---+----+------+
| 1 |  1 | John |
+---+----+------+
```

The original row-number and column-name form is still supported:

```text
SELECT users CELL 2 salary
```

Filtering only displays results; it does not change or delete the stored rows.

### `SORT` — reorder the table's rows

Unlike `SELECT ... ORDER BY`, the `SORT` command changes the row order in the
table itself. Sort by any column name or spreadsheet letter; ascending order
is the default:

```text
SORT payroll salary
SORT payroll salary DESC
SORT students name
```

Text sorts alphabetically ignoring case and accents, numbers sort numerically,
and `NULL` values stay last in either direction. After sorting, row numbers
refer to the new positions, which affects commands such as `SELECT ... ROW`,
`UPDATE`, and `DELETE`. The changed order remains in memory until changed
again; use `SAVE` to persist it to a database file.

### `DELETE` — remove rows, columns, or cell contents

Delete a row by its 1-based position, or clear a cell by its spreadsheet
address. Clearing a cell sets its value to `NULL` and keeps the table shape:

```text
DELETE students ROW 2
DELETE students CELL B2
```

Columns can be removed by letter or column name. The schema and values are
removed for each selected column:

```text
DELETE students COLUMN B age
```

Or delete rows that match a condition or all supplied key/value pairs:

```text
DELETE students WHERE age >= 21
DELETE users KEY name:john id:1
```

`KEY` compares each typed column value for equality and deletes rows matching
all supplied pairs. Deleting a row removes it; deleting a cell clears it to
`NULL`.

Supported comparison operators are `=`, `!=`, `>`, `<`, `>=`, and `<=`. Put
spaces around the operator.

### `DROP` — remove a table

MiniDB asks you to confirm before dropping a table:

```text
DROP students
```

Answer `y` to confirm or `n` to cancel.

### `SAVE` — save the current database

Save to the currently selected database file:

```text
SAVE
```

Or save to another named file in `databases/`:

```text
SAVE backup
```

MiniDB adds `.json` when the filename does not already end in `.json`. Saving
writes the **whole current in-memory database** to the chosen file; it is not
an append-only operation. If that file already exists, its previous contents
are copied to a `.bak` file before it is replaced.

### `LOAD` — open a saved database

Load the current database file, or specify another file:

```text
LOAD
LOAD backup
```

Loading asks for confirmation because it replaces the database currently in
memory. Any unsaved changes in memory are lost if you confirm. A named file
such as `backup.json` is not loaded automatically at startup; use `LOAD backup`
to open it. After loading, `SAVE` without a name saves back to that file.
MiniDB validates the database structure, row lengths, and column value types.
Invalid files are rejected with an error instead of being loaded.

### `HELP` — see command help

```text
HELP
HELP INSERT
```

`HELP` lists commands. `HELP` followed by a command name shows its usage and
examples.

### `EXIT` — return, switch databases, or quit

```text
EXIT
EXIT TO archive
EXIT ALL
```

`EXIT` returns to the database chooser. `EXIT TO archive` switches directly to
an existing database; if it does not exist, MiniDB asks before creating it.
Declining keeps you in the current database. Use quotes for names containing
spaces, for example `EXIT TO "sales archive"`. `EXIT ALL` closes the program.
Switching databases does not save changes automatically; use `SAVE` first.

## Saving and loading: a typical session

```text
CREATE students id:int name:str age:int
INSERT students 1 Ali 20, 2 Sara 22
SELECT students
SAVE
EXIT
```

When MiniDB starts again, choose the same database file to continue with the
saved tables and rows:

```text
INSERT students 3 Omar 21
SAVE
```

The second save writes all three rows from memory. It does not discard the
first two rows, provided the database was loaded from the save file first.

## Project files

```text
.
├── main.py        # Application entry point and default database startup
├── shell.py       # Reads command lines and dispatches commands
├── commands.py    # Implements CREATE, ALTER, INSERT, UPDATE, SELECT, SORT, DELETE, DROP, SAVE, LOAD, HELP
├── database.py    # Database and table collection behavior
├── table.py       # Table columns, row validation/access, selection, deletion, display
├── config.py      # Supported types, operators, help text, and database folder
├── storage.py     # JSON serialization and file save/load operations
├── errors.py      # MiniDB-specific exception classes
├── databases/     # Selected JSON databases, created at runtime
├── tests/         # Automated unit tests
└── notes/         # Learning notes
```

Database files and their backups are local data, not Python source code. The
repository's `.gitignore` excludes the `databases/` folder, the legacy
root-level `minidb.json`, temporary save files, and `.bak` files.

## Run the tests

From the project folder:

```text
python -m unittest discover -s tests -v
```

The tests cover database and table behavior, command handling, shell behavior,
JSON serialization, save/load, and error cases.

## Current limitations and possible next steps

This project is still evolving. Some useful areas to explore next are:

- Allow selected columns and row filters to be combined in one `SELECT`.
- Add more query features, such as conditional updates or searching across tables.
- Improve command syntax and error messages as the command set grows.
- Add project documentation, packaging, and broader test coverage over time.

These are possible future improvements, not features currently implemented.
The project is intentionally being developed step by step as a way to learn.

## Learning note

MiniDB is a work in progress. I am using it to practise building a program in
small pieces, testing behavior, and learning how data can be represented and
stored. See [the unit suffix learner notes](./notes/UNIT_SUFFIX_EXPLANATION.md)
for a walkthrough of how display units stay separate from numeric values, and
[the UPDATE learner note](./notes/UPDATE_EXPLANATION.md) for how typed updates
and ranges work. The [sorting learner note](./notes/SORT_EXPLANATION.md)
explains `ORDER BY` and how sorted display order relates to stored rows.
Suggestions and constructive feedback are welcome.
