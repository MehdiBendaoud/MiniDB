# Sorting Rows: Learner Notes

## What changed

`SELECT` can display a table sorted by one of its columns with `ORDER BY`:

```text
SELECT payroll ORDER BY salary
SELECT payroll ORDER BY salary DESC
SELECT students ORDER BY name ASC
```

`ASC` means ascending and is the default, so it can be left out. `DESC` means
descending. You can identify a column by its name or its spreadsheet letter.

## How values are sorted

Each column is sorted according to its stored value:

- Text is ordered alphabetically without case or accent sensitivity.
- Integers and floats are ordered numerically, not as text.
- Boolean values sort from `False` to `True` in ascending order.
- `NULL` values appear after non-`NULL` values in either direction.

For example, salaries `900`, `1200`, and `3000` sort in that numeric order.
Sorting them as text would incorrectly place `"1200"` before `"900"`.

Rows with the same sort value keep their existing relative order.

## Display order versus stored order

`SELECT ... ORDER BY` only changes the order in which rows are displayed. It
does not change the stored table, and displayed row numbers continue to
identify each row's original position:

```text
SELECT users ORDER BY salary DESC
```

If the original salaries in rows 1, 2, and 3 are `2500`, `3500`, and `4200`,
the display order is rows 3, 2, 1. Those row labels still refer to the
original table positions.

To actually reorder the table's rows, use the `SORT` command:

```text
SORT users salary DESC
```

This changes the in-memory table order. Row numbers then refer to the new
positions, so later `SELECT ... ROW`, `UPDATE`, and `DELETE` commands use that
new order. Use `SAVE` to persist the reordered table to a file.

## How it works in the project

`cmd_select()` recognizes the `ORDER BY` words and the optional direction.
`Table.sort_with_row_numbers()` finds the selected column, sorts row references,
and returns both the sorted rows and their original 1-based row numbers. The
table display method then formats the result as usual. The `SORT` command
reuses that sorting logic, then replaces the table's row order.

Sorting works on the table's full displayed result. It cannot yet be combined
with a `WHERE` filter or column projection in the same command.

## Try it

```text
CREATE payroll name:str salary:int
INSERT payroll Zoe 2500, alice 3200, Alice 2900
SELECT payroll ORDER BY salary
SELECT payroll ORDER BY salary DESC
SELECT payroll ORDER BY name
SORT payroll salary DESC
```

Try clearing one salary with `UPDATE payroll CELL B2 NULL`, then sort by salary
again to see that `NULL` is displayed last in both directions.
