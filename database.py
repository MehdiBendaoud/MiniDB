from errors import TableExistsError, TableNotFoundError
from table import Table


class Database:
    def __init__(self, name):
            self.name = name
            self.tables = {}
            
    def table_exist(self, name):
        return name in self.tables
    
    def create_table(self, name, columns, units=None):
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
        db = cls(data["name"])
        for name, table_data in data["tables"].items():
            db.tables[name] = Table.from_dict(name, table_data)
        return db
            
        
    