# UPDATE: Learner Notes

## What UPDATE can do

`UPDATE` changes values in an existing table without changing its row count or,
except for a selected cell range, its column count:

```text
UPDATE users CELL B2 Mia
UPDATE users ROW 2 2 Mia 31
UPDATE users ROW 2 NULL
UPDATE users COLUMN age 30
UPDATE users RANGE B2:C3 NULL
```

- `CELL` changes one value. A cell can be named by spreadsheet address or by
  row number and column name.
- `ROW` replaces every value in one row. Give one value for every column, in
  column order. A single `NULL` clears the whole row.
- `COLUMN` puts one value in every row of a column. The column can be named by
  its letter or its schema name.
- `RANGE` addresses an inclusive rectangle. One value fills every cell;
  otherwise, supply one value per cell from left to right, then top to bottom.

The value `NULL` (case-insensitive) becomes Python `None` and is displayed as
`NULL`. Other values are converted to the destination column's Python type.

## How it fits the project

The schema is an ordered list such as `[("id", int), ("name", str)]`, and rows
are lists such as `[1, "Mia"]`. Column letters use that same order: `A` is
index 0, `B` is index 1, and so on. Row addresses are 1-based, while Python
list indexes are 0-based.

The shell uses `shlex` to split a command into words, then dispatches the
`UPDATE` command through `COMMANDS` in `commands.py`. The command layer parses
the target and converts text values. The `Table` layer checks the target,
checks each converted value against the column type, and applies the changes.

For example, `UPDATE users RANGE A1:B2 3 Ali 4 Sara` converts the values by
destination column and updates in row-major order:

| Cell | Value |
| --- | --- |
| A1 | 3 |
| B1 | Ali |
| A2 | 4 |
| B2 | Sara |

## Why validation happens before changes

Bulk updates must not leave a table half changed. The table first validates
every row, column, and value, and builds replacement row copies. It only
replaces the stored rows after all validations succeed. Thus, if the last
value in a range cannot be converted to its column's type, earlier cells in
that range are not changed.

This is the same idea as a small transaction: either the whole requested
update succeeds, or none of it is applied.

## Try it

Create a table and try several kinds of update:

```text
CREATE users id:int name:str age:int
INSERT users 1 John 25, 2 Mia 30
UPDATE users CELL B1 "John Smith"
UPDATE users ROW 2 3 Sara 31
UPDATE users COLUMN age 32
UPDATE users RANGE A1:B2 NULL
SELECT users
```

Then try a bad value such as `UPDATE users CELL A1 hello`. The conversion
should fail and the stored cell should keep its old value.

Run the test suite from the project directory with:

```text
python -m unittest discover -s tests -v
```

## Current boundary and next steps

- `UPDATE` targets cells, rows, columns, and rectangular ranges directly.
- Conditional updates such as `UPDATE users WHERE age > 25 SET age 26` are not
  implemented yet.
- Because `NULL` means Python `None`, the literal text `NULL` is currently
  reserved and cannot be assigned through this command.
- Boolean values still use Python's existing `bool(text)` conversion; for
  example, any non-empty text converts to `True`.

Possible exercises are to add conditional updates, define an explicit
`TRUE`/`FALSE` parser, or allow assignments to multiple selected columns.
