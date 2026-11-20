from database import Database
from table import Table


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
            pass 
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
    