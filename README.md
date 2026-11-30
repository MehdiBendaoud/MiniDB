# MiniDB

MiniDB is a small command-line database project I am building as a second-year
computer science student. I made it to practise Python, problem-solving, and
writing commands that work with structured data.

It is a learning project and is **not finished**. It is not intended to replace
a production database. The current version lets you create tables, add and
inspect rows, delete data, and save or load a database using a JSON file.

## What it can do

- Create databases and tables with named, typed columns.
- Store multiple rows in each table.
- Insert one row or several comma-separated rows in one command.
- Display numeric values with optional per-column suffixes such as `$` or `%`.
- Display a table's rows in a readable, aligned format.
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

If the default `minidb.json` file exists, MiniDB loads it automatically and
prints the path it loaded. Otherwise, it starts with an empty database named
`minidb`.

The default save file is `minidb.json` in the project folder. Use `EXIT` to
leave the command prompt.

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

Table names must be unique within the database. Creating a table that already
exists reports an error. Units can only be used with `int` and `float` columns.
They are formatting metadata, not part of the column name or stored value.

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

Access a complete row by its 1-based position, or one cell by row position and
column name:

```text
SELECT users ROW 2
SELECT users CELL 2 salary
```

Filtering only displays results; it does not change or delete the stored rows.

### `DELETE` — remove rows

Delete by row number. Row numbers start at 1 and refer to the current displayed
order:

```text
DELETE students ROW 2
```

Or delete rows that match a column condition:

```text
DELETE students WHERE age >= 21
```

Supported comparison operators are `=`, `!=`, `>`, `<`, `>=`, and `<=`. Put
spaces around the operator.

### `DROP` — remove a table

MiniDB asks you to confirm before dropping a table:

```text
DROP students
```

Answer `y` to confirm or `n` to cancel.

### `SAVE` — save the current database

Save to the default file:

```text
SAVE
```

Or save to a named file:

```text
SAVE backup
```

MiniDB adds `.json` when the filename does not already end in `.json`. Saving
writes the **whole current in-memory database** to the chosen file; it is not
an append-only operation. If that file already exists, its previous contents
are copied to a `.bak` file before it is replaced.

### `LOAD` — open a saved database

Load the default file, or specify another file:

```text
LOAD
LOAD backup
```

Loading asks for confirmation because it replaces the database currently in
memory. Any unsaved changes in memory are lost if you confirm. A named file such
as `backup.json` is not loaded automatically at startup; use `LOAD backup` to
open it.

### `HELP` — see command help

```text
HELP
HELP INSERT
```

`HELP` lists commands. `HELP` followed by a command name shows its usage and
examples.

### `EXIT` — leave MiniDB

```text
EXIT
```

## Saving and loading: a typical session

```text
CREATE students id:int name:str age:int
INSERT students 1 Ali 20, 2 Sara 22
SELECT students
SAVE
EXIT
```

When MiniDB starts again, it loads the default file if it exists. You can then
continue with the saved tables and rows:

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
├── commands.py    # Implements CREATE, INSERT, SELECT, DELETE, DROP, SAVE, LOAD, HELP
├── database.py    # Database and table collection behavior
├── table.py       # Table columns, row validation/access, selection, deletion, display
├── config.py      # Supported types, operators, help text, and default file path
├── storage.py     # JSON serialization and file save/load operations
├── errors.py      # MiniDB-specific exception classes
├── minidb.json    # Default database file, created/updated when saved
├── tests/         # Automated unit tests
└── notes/         # Learning notes
```

The default database file and its backup are local data files, not Python source
code. The repository's `.gitignore` excludes `minidb.json`, temporary save
files, and `.bak` files.

## Run the tests

From the project folder:

```text
python -m unittest discover -s tests -v
```

The tests cover database and table behavior, command handling, shell behavior,
JSON serialization, save/load, and error cases.

## Current limitations and possible next steps

This project is still evolving. Some useful areas to explore next are:

- Add sorting and more advanced query options.
- Allow selected columns and row filters to be combined in one `SELECT`.
- Improve boolean input parsing. Currently the `bool` type uses Python's
  built-in conversion, where any non-empty text (including `"False"`) converts
  to `True`.
- Add more query features, such as updating rows or searching across tables.
- Validate malformed or incomplete database files more thoroughly.
- Improve command syntax and error messages as the command set grows.
- Add project documentation, packaging, and broader test coverage over time.

These are possible future improvements, not features currently implemented.
The project is intentionally being developed step by step as a way to learn.

## Learning note

MiniDB is a work in progress. I am using it to practise building a program in
small pieces, testing behavior, and learning how data can be represented and
stored. See [the unit suffix learner notes](./notes/UNIT_SUFFIX_EXPLANATION.md)
for a walkthrough of how display units stay separate from numeric values.
Suggestions and constructive feedback are welcome.
