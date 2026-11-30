# Display Units for Numeric Columns

## What this feature does

A column can now have a display suffix, such as `$` or `%`. MiniDB adds the
suffix when it displays a value, but keeps the value as an ordinary number in
the database.

This distinction matters: a salary should still be comparable with another
salary. If MiniDB stored `"3000$"` as text, numeric comparisons such as
`salary > 2500` would not work as expected.

## Create columns with units

Add the unit in parentheses after the column name and before the colon:

```text
CREATE payroll name:str salary($):float bonus(%):int
```

The actual column names are still `name`, `salary`, and `bonus`. Only `int` and
`float` columns can have units.

## Insert the number, not the suffix

Do not type `$` or `%` in the inserted value:

```text
INSERT payroll John 3000 40
SELECT payroll
```

The displayed headers and values will include the units, for example
`salary($)` with `3000.0$`, and `bonus(%)` with `40%`. The values held in memory
remain `3000.0` and `40`.

The suffix is appended after the number, as in `3000.0$`. This is a simple
display convention; it does not do currency conversion or percentage
calculations.

## Filtering still uses numbers

Because the values remain numeric, filters can compare them normally. Use the
plain number in the command:

```text
SELECT payroll WHERE salary > 2500
DELETE payroll WHERE bonus >= 50
```

Do not include the suffix in the comparison value.

## Saving and loading

MiniDB stores a unit mapping in the table's JSON data, separately from its
column names and row values. Saving and loading therefore preserves the
formatting. Older database files without unit metadata continue to load with no
units on their columns.

## Implementation overview

1. `CREATE` parses definitions such as `salary($):float`.
2. The table stores `salary` as the column name and `$` as display metadata.
3. `INSERT` converts the input to a float and stores that numeric value.
4. `Table.display()` appends the suffix only while formatting the value and
   adds it to the column heading.
5. Serialization writes the metadata alongside the table schema so it survives
   a restart.

This keeps presentation separate from data, which is useful when you later add
more numeric operations or query features.
