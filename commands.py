from errors import TypeMismatchError, TableExistsError, TableNotFoundError, ColumnError
import operator


OPERATORS = {
    "=": operator.eq,
    "!=": operator.ne,
    ">": operator.gt,
    "<": operator.lt,
    ">=": operator.ge,
    "<=": operator.le,
}

TYPES = {
    "int": int,
    "float": float,
    #"double": double,
    "str": str,
    "bool": bool
}



# condition building methode to convert shell input condition into real condition to use as a command.
def build_condition(table, column, op, raw_value):
    if op not in OPERATORS:
        raise ValueError(f"Unknown operator '{op}'")
    
    for col_name, col_type in table.columns:
        if col_name == column:
            value = col_type(raw_value)
            compare = OPERATORS[op]
            return lambda row: compare(row[column], value)
    raise ColumnError(f"Column '{column}' does not exist.")


def cmd_create(db, args):
    usage = "Usage: CREATE <table> <column1:type1> <column2:type2> ..."
    if len(args) < 2:
        raise ValueError(usage)

    columns = []
    name = args[0]

    for arg in args[1:]:
        column = arg.split(":")
        if len(column) != 2:
            raise ValueError(f"Invalid column definition: {arg}")
        data_name, type_name = column
        if type_name not in TYPES:
            raise ValueError(f"Unknown type: {type_name}")

        columns.append((data_name, TYPES[type_name]))
    db.create_table(name, columns)
    print(f"--> table {name} created.")


    
# row insert command methode to insert row into real row to insert into into table.
def cmd_insert(db, args):
    if len(args) < 2:
        raise ValueError("Usage: INSERT <table> <value1> <value2> ...")
    table = db.get_table(args[0])
    raw_values = args[1:]
    if len(raw_values) != len(table.columns):
        raise ColumnError(
            f"Expected {len(table.columns)} values, got {len(raw_values)}"
        )
    row = [col_type(v) for (_, col_type), v in zip(table.columns, raw_values)]
    table.insert(row)
    print(f"--> row {row} inserted")
        



# table select command methode to convert row into real row to select table from database.
def cmd_select(db, args):
    if len(args) != 1:
        raise ValueError("Usage: SELECT <table>")
    db.get_table(args[0]).display()
        



# row delete command methode to convert (index/condition) input into real input to delete from table.
def cmd_delete(db, args):
    usage = "Usage: DELETE <table> ROW <n>  |  DELETE <table> WHERE <col> <op> <value>"
    if len(args) < 2:
        raise ValueError(usage)

    table = db.get_table(args[0])
    mode = args[1].upper()

    if mode == "ROW" and len(args) == 3:
        removed = table.delete(index = int(args[2]))
        print(f"--> row {removed} deleted")
    elif mode == "WHERE" and len(args) == 5:
        condition = build_condition(table, args[2], args[3], args[4])
        count = table.delete(condition)
        print(f"{count} row(s) deleted")
    else:
        raise ValueError(usage)

    
    
COMMANDS = {
    "CREATE": cmd_create,
    "INSERT": cmd_insert,
    "SELECT": cmd_select,
    "DELETE": cmd_delete,
}
    
    
