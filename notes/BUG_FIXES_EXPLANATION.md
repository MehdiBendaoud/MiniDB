# Bug Fixes: Learner Notes

## What changed

A project review found several edge cases where MiniDB could store incorrect
values, crash on bad input, or report a misleading result. The fixes preserve
the existing command style while validating input at the point it enters or
leaves the database.

## Boolean and float values

Python treats every non-empty string as true, so the built-in conversion
`bool("False")` returns `True`. MiniDB now parses boolean text explicitly:

- `true` and `1` become `True`.
- `false` and `0` become `False`.
- Any other spelling is rejected.

The same conversion is used by `INSERT`, `UPDATE`, and `WHERE`, so each
command interprets a value consistently. For example:

```text
CREATE flags enabled:bool
INSERT flags False
SELECT flags WHERE enabled = 0
```

Float columns also reject `NaN` and positive or negative infinity. These
values do not have a normal numeric sort order, so accepting them could make
sorting appear to succeed while leaving rows misordered. Finite-value checks
apply to command input, direct table updates/inserts, and loaded files.

## Validating loaded data and schemas

`LOAD` now validates the database structure before accepting it. It checks that
the database and table data have the expected shapes, column definitions are
valid and unique, every row has the right number of values, and each value
matches its column type or is `NULL`. An invalid file raises a `StorageError`
instead of leaving malformed data available to later commands.

New tables also reject duplicate column names. Previously, a condition such as
`WHERE name = Ali` could behave incorrectly because a row dictionary cannot
represent two columns with the same key.

## Shell and save-file edge cases

- Pressing Ctrl+D (end of input) or Ctrl+C at the prompt exits the shell
  cleanly instead of printing a traceback.
- `INSERT` now distinguishes commas inside quoted values from commas that
  separate rows. This allows a comma to be inserted as a value:

  ```text
  CREATE punctuation value:str
  INSERT punctuation ","
  ```

- Saving serializes the data before opening the temporary file. If a
  filesystem operation fails after the temporary file is created, MiniDB
  attempts to remove it and reports a cleanup failure explicitly.

## Alphabetical sorting

Text sorting now ignores case and decomposable accents, so a name such as
`Émile` sorts alongside `Emile` instead of after unaccented names beginning
with `z`. This uses Unicode normalization and is not a locale-specific
collation system.

## Where the fixes live

- `convert_value()` in `config.py` provides shared boolean and finite-float
  conversion for `INSERT`, `UPDATE`, and `WHERE`.
- `Table.from_dict()` and `Database.from_dict()` validate loaded schemas and
  rows; `load_database()` reports invalid files as `StorageError`.
- `run_shell()` handles terminal interruptions and parses `INSERT` commas
  without splitting quoted values.
- `save_database()` cleans up its temporary file after filesystem failures.
- `sort_with_row_numbers()` in `table.py` normalizes text keys before sorting.

Run the test suite from the project directory with:

```text
python -m unittest discover -s tests -v
```
