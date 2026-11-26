from errors import TableExistsError, TableNotFoundError
from table import Table

class Database:
    def __init__(self, name):
            self.name = name
            self.tables = {}
            
    def name_exist(self, name):
        return name in self.tables
    
    def create_table(self, name, columns):
        if not self.name_exist(name):
            table = Table(name, columns)
            self.tables[name] = table
        
        else: raise TableExistsError("error : table already exist.")
        
    
    def get_table(self, name):
        if self.name_exist(name):
            return self.tables[name]
        
        else:
            raise TableNotFoundError("error : table not found.")
        
    def drop_table(self, name):
        if self.name_exist(name):
            del self.tables[name]
              
        else:
            raise TableNotFoundError("error : table not found or already deleted.")
        
    
    def list_table(self):
        return [table for table in self.tables]
    
    
    def to_dict(self):
        return {"name": self.name,
                "tables" : self.tables}
            
        
    