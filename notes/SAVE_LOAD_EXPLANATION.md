# SAVE and LOAD: Simple Explanation

## What I changed

I checked the reported data-loss problem. In the normal workflow, the program
already loads the default database when it starts. I tested this sequence:

1. Load a database containing old rows.
2. Add a new row.
3. Save the database.
4. Load it again.

The old rows and the new row were all still there. Because I could not reproduce
the data loss, I did **not** change how saving works.

I made two small changes:

- Added a note to `HELP SAVE` explaining that saving replaces the file with the
  current database and creates a `.bak` copy of the previous file.
- Added a test to check that old rows remain after reopening, adding a row, and
  saving again.

The full test suite passed: **82 tests**.

## How SAVE works

Think of the database in two places:

- **Memory**: the database currently open in the program.
- **File**: the saved JSON copy on your computer.

When you use `INSERT`, the row is added to the database in memory. When you use
`SAVE`, the program writes the complete database from memory to the file. It
does not add just the newest row to the file.

For example, if memory contains rows `Ali` and `Sara`, then you insert `Omar`,
memory contains all three rows. Saving writes all three rows to the JSON file.

The file is replaced with this saved copy. If the file already existed, the
previous copy is kept as a backup ending in `.bak`.

## How LOAD works

`LOAD` reads a saved JSON file and replaces the database currently in memory
after you confirm. Any unsaved changes in memory are lost when you confirm.

When you start the program normally, `main.py` loads the default database file
automatically if it exists.

## A safe workflow

1. Start the program and check that it says it loaded the expected file.
2. Use `SELECT <table>` to check that your old rows are present.
3. Insert your new rows.
4. Use `SAVE`.
5. After restarting, use `SELECT <table>` again.

If you use `SAVE backup`, the file is named `backup.json`. On the next start,
the program still loads the default file. To open `backup.json`, use `LOAD
backup` and confirm.

## What to check if rows disappear

- If old rows are missing from `SELECT` **before** saving, they were not in the
  database currently held in memory.
- If they are present before saving but missing after restarting, check that
  the save path is the same as the file loaded at startup.
- If a previous save was overwritten, check for the matching `.bak` file.
