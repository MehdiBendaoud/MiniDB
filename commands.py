from errors import TypeMismatchError, TableExistsError, TableNotFoundError, ColumnError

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
        


def cmd_select(db, args):
    if len(args) != 1:
        raise ValueError("Usage: SELECT <table>")
    db.get_table(args[0]).display()
        
    
    
def cmd_delete(db, args):
    if len(args) != 3:
        raise ValueError("Usage: DELETE <table> <column> <value>")
    table = db.get_table(args[0])
    column, raw_value = args[1], args[2]

    for i, (col_name, col_type) in enumerate(table.columns):
        if col_name == column:
            value = col_type(raw_value)
            count = table.delete(lambda row: row[i] == value)
            print(f"{count} row(s) deleted")
            return

    raise ColumnError(f"Column '{column}' does not exist.")


COMMANDS = {
    "INSERT": cmd_insert,
    "SELECT": cmd_select,
    "DELETE": cmd_delete,
}
    
    
