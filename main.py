from database import Database
from table import Table
from errors import TableExistsError, TableNotFoundError


def run_shell():
    type_map = {
    "int": int,
    "str": str,
    "float": float,
    "bool": bool
    }
    
    db =  Database("Minidb")
    while True:
        input_command = input("minidb> ").strip()
        if input_command == "EXIT":
            print("Exiting the shell.")
            break
        
        elif input_command == "HELP":
            print("Available commands:")
            print("#  HELP - Show this help message")
            print("#  CREATE TABLE <table_name> - Create a new table")
            print("#  INSERT INTO <table_name> VALUES (<value1>, <value2>, ...) - Insert a new row into a table")
            print("#  SELECT * FROM <table_name> - Select all rows from a table")
            print("#  DELETE FROM <table_name> WHERE <condition> - Delete rows from a table")
            print("#  EXIT - Exit the shell")
        
        elif input_command == "CREATE TABLE":
            table_name = input("Table name :").strip()
            columns_input = input("Columns: (name:type,...): ")
            
            result = columns_input.split(",")
            columns = []
            
            for part in result:
                part = [item.strip() for item in part.split(":")]
                if part[1] in type_map:
                    part[1] = type_map[part[1]]
                else:
                    raise ValueError("error: type invalid")
                
                part = tuple(part)
                columns.append(part)
                
            db.create_table(table_name, columns)
            print(f"Table '{table_name}' created successfully!")
            
                
                 
        elif input_command == "INSERT INTO":
            while True:
                try:
                    table_name = input("Table name :").strip()
                    table = db.get_table(table_name)
                    break   
                 
                except TableNotFoundError:
                    print(f"table no found in <{db.name}>")
            
            print(f"tab/ {table_name} /")
            cols = table.columns
            while True:
                try:
                    n = int(input("enter numbre of rows you want to add: "))
                    break
                except ValueError:
                    print("invalid.")
            
            for i in range(n):
                row = []
                print("----------row {i+1}-----------")
                for col_name, col_type in cols:
                    while True:
                        try:
                            val = col_type(input(f"enter {col_name}|{col_type}: "))
                            row.append(val)
                            break
                        
                        except ValueError as e:
                            print("wrong data type.")
                          
                table.insert(row)
                print(f"--> row {row} inserted")
                
            print(f"{n} rows inserted to <{table_name}>.")
            
            
                    
            
            
        
                
               
        elif input_command == "SELECT":
            pass
        elif input_command == "DELETE FROM":
            pass
        
        elif not input_command:
            print("No command entered. Please enter a command.")
            
        else:
            print("Unknown command. Type 'HELP' for a list of available commands.")
            
        
        
if __name__ == "__main__":
    run_shell()
    