# MiniDB Desktop Interface: Learner Guide

This note explains how to use the MiniDB desktop application and how its
interface connects to the existing database and command code. The goal is to
make the desktop version easier to understand without treating it as a
separate database implementation.

## Starting the desktop app

Install the desktop dependency and start MiniDB from the project folder:

```text
python -m pip install -r requirements.txt
python app.py
```

The GUI needs PySide6. The terminal version, started with `python main.py`,
continues to use the same commands and database logic.

On Windows, `scripts/create_desktop_shortcut.ps1` can create a MiniDB shortcut
on the current user's Desktop. It points to `pythonw.exe`, so starting the
shortcut does not open a terminal window. The script expects Python to be
available on `PATH`.

## Choosing a database

At startup, MiniDB shows the database files in the `databases/` folder. Choose
one to open it, or choose the option to create a database and enter a name.
The program creates the folder when needed and stores each database as a JSON
file. Choosing an existing file opens it; if you try to create a database with
a name already in use, MiniDB reports the duplicate rather than overwriting
the file.

The optional **Reopen last database on start** setting skips the chooser when
the previously used file is still available. If it is missing, MiniDB returns
to the chooser. The remembered database is identified by its file name, which
can differ from the database's internal name after using `LOAD`.

## Reading the window

The window has two resizable splitters:

```text
+----------------------+----------------------------------+
| Database and tables  | Command history                  |
|                      |                                  |
|                      |                                  |
| New database         | Command input             [Run]  |
| New table                                  |
| Refresh              | Results (hidden until needed)    |
| Settings             |                                  |
+----------------------+----------------------------------+
```

The left side is the database sidebar. The right side contains the command
history and input at the top, with a results panel below it. Drag the splitter
bars to change the amount of space used by each area. The results panel starts
hidden and appears when a command has a table or text result.

The status bar at the bottom shows the current database, the number of tables,
and the total number of rows. An asterisk marks unsaved changes.

## Database sidebar

The tree lists the open database, its tables, and each table's columns. Column
entries show their type and, when present, their display unit.

- **New database** asks for a name, creates the JSON file, and opens it.
- **New table** asks for a table definition and runs the normal `CREATE`
  command. For example: `users id:int name:str`.
- **Refresh** rebuilds the tree from the current in-memory database.
- **Settings** opens the preferences dialog.
- Right-click the database to choose/open another database.
- Right-click a table or one of its columns to view or drop that table.

Dropping a table can ask for confirmation, depending on the delete/drop
confirmation setting.

## Entering commands

Type a normal MiniDB command in the input line and press **Enter** or click
**Run**. The GUI sends the command through the same shell dispatcher as the
terminal program. Commands such as `CREATE`, `INSERT`, `SELECT`, `UPDATE`,
`DELETE`, `DROP`, `SAVE`, `LOAD`, `HELP`, and `EXIT` therefore keep their
existing syntax and database behavior.

The GUI uses dialogs instead of terminal prompts for confirmations. `LOAD`
asks before replacing the current in-memory database. `DELETE` and `DROP`
confirmations can be switched on or off in Settings. If a confirmation is
declined, the command is cancelled and the database is left unchanged.

The `EXIT` commands have these meanings in the desktop app:

- `EXIT` returns to the database chooser.
- `EXIT TO archive` switches directly to an existing database named `archive`.
  If it does not exist, MiniDB asks before creating it.
- `EXIT ALL` closes the application.

The same unsaved-changes warning is used when switching databases from the
sidebar or closing the window.

## Command history, completion, and highlighting

Submitted commands and their messages appear in the command history. Commands
are colored separately from results; successful output is green and errors
are red. The welcome text includes a few starter commands.

The input provides these keyboard helpers:

- Press **Up** and **Down** to browse commands submitted during the current
  app session. The text you were typing is restored when you move past the
  newest history entry.
- Type the start of a command, keyword, type, table, or column name to show
  matching completions. Press **Tab** or **Enter** to insert the selected
  completion, or **Escape** to close the popup.
- Press **Enter** when the completion popup is closed to run the command.
- Press **Ctrl+S** to save the current database.

Syntax highlighting is applied while typing and to command lines in the
history. Commands, keywords, types, quoted strings, and numbers use different
colors. `DROP` and `DELETE` are emphasized as destructive commands.

## Viewing results

Commands such as `SELECT` show results in the lower panel. `HELP` shows its
text there as well. Click **Close** to hide the panel; it will appear again
when another result is shown.

For table results:

- The first column displays the original row number.
- Each data header shows a spreadsheet-style column letter and column name;
  units appear in the header when the column has one.
- Numeric values are right-aligned, `NULL` values are grey, and rows alternate
  background colors.
- Click a header to sort the visible result. This only reorders the view; it
  does not change the stored rows.

This view-only header sorting differs from the `SORT` command, which changes
the row order in the in-memory table. `SELECT ... ORDER BY ...` sorts only the
selected result and preserves the original row numbers.

## Saving and unsaved changes

Edits are made to the database in memory. Press **Ctrl+S** or run `SAVE` to
write the current database to its JSON file. When overwriting an existing
file, MiniDB keeps a `.bak` copy of the previous file.

Running `SAVE archive` is a Save As operation: the current database is written
to `archive.json`, and its displayed name and remembered startup file become
`archive`. If a different file named `archive.json` already exists, MiniDB
asks before replacing it. The original file is backed up as `.bak`.

The window title and status bar mark changes that have not been saved. When
you try to switch databases or close MiniDB, choose one of the following:

- **Save** writes the current database, then continues with the switch/close.
- **Discard** continues without saving the in-memory changes.
- **Cancel** stays in the current database/window.

Autosave is off by default. When enabled, a successful command saves the
database whenever it is dirty, except for `LOAD` and `SAVE` themselves.
`LOAD` replaces the in-memory database only after confirmation and makes the
loaded state the new saved state.

Desktop preferences are stored separately in `settings.json`, which is
ignored by Git. Available settings are:

| Setting | Default | What it controls |
| --- | --- | --- |
| Theme | Light | Light or dark interface colors |
| Font size | 10 | Interface font size, from 8 to 24 |
| Confirm before delete/drop | On | Confirmation dialogs for `DELETE` and `DROP` |
| Autosave changes | Off | Save after successful changes |
| Reopen last database on start | Off | Skip the chooser when the last file exists |

## How the interface reuses the project

The GUI is a presentation layer around the existing MiniDB logic:

1. `app.py` creates the Qt application, loads settings, and opens or asks for
   a database.
2. `gui/main_window.py` builds the split layout, sidebar, history, results,
   status bar, dialogs, and save/switch behavior.
3. `gui/database_picker.py` and `database_files.py` choose, create, and open
   JSON databases in `databases/`.
4. `gui/highlighting.py`, `gui/themes.py`, and `gui/settings_dialog.py`
   provide command editing, highlighting, themes, and preferences.
5. `shell.execute_line()` dispatches GUI commands to the existing handlers in
   `commands.py`. The GUI supplies confirmation callbacks instead of calling
   terminal `input()`.
6. `Table.display()` still prints the terminal table, but also returns a
   structured `TableDisplay` containing columns, rows, units, and original row
   numbers. The GUI renders that data directly; it does not parse ASCII output.

This keeps the terminal program working while allowing the desktop app to show
database results with native Qt widgets.

## Running the tests

From the project folder:

```text
python -m unittest discover -s tests -v
```

The GUI tests use Qt's offscreen mode so they can test layout, commands,
results, settings, and unsaved-change behavior without opening a visible
window.
