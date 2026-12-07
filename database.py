from errors import TableExistsError, TableNotFoundError
from table import Table


class Database:
    def __init__(self, name):
            self.name = name
            self.tables = {}
            self.path = None
            
    def table_exist(self, name):
        return name in self.tables
    
    def create_table(self, name, columns, units=None):
        if not isinstance(name, str) or not name:
            raise ValueError("Table names must be non-empty text.")
        if not self.table_exist(name):
            table = Table(name, columns, units)
            self.tables[name] = table
        
        else: raise TableExistsError("error : table already exist.")
        
    
    def get_table(self, name):
        if self.table_exist(name):
            return self.tables[name]
        
        else:
            raise TableNotFoundError("table not found.")
        
    def drop_table(self, name):
        self.get_table(name)
        del self.tables[name]
              
        
        
    def list_table(self):
        return [table for table in self.tables]
    
    
    def to_dict(self):
        return {
            "name": self.name,
            "tables": {name: table.to_dict() for name, table in self.tables.items()}
        }
        
    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict):
            raise ValueError("Database data must be an object.")

        name = data.get("name")
        if not isinstance(name, str) or not name:
            raise ValueError("Database name must be non-empty text.")
        tables = data.get("tables")
        if not isinstance(tables, dict):
            raise ValueError("Database tables must be an object.")

        db = cls(name)
        for table_name, table_data in tables.items():
            if not isinstance(table_name, str) or not table_name:
                raise ValueError("Table names must be non-empty text.")
            db.tables[table_name] = Table.from_dict(table_name, table_data)
        return db
            
        
    