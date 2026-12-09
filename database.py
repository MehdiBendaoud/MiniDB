from errors import TableExistsError, TableNotFoundError
from table import Table
from copy import deepcopy


class Database:
    def __init__(self, name):
            self.name = name
            self.tables = {}
            self.path = None
            self._undo_stack = []
            self._redo_stack = []

    def record_mutation(self, before):
        after = self.to_dict()
        if before == after:
            return
        self._undo_stack.append(deepcopy(before))
        if len(self._undo_stack) > 50:
            self._undo_stack.pop(0)
        self._redo_stack.clear()

    def undo(self):
        if not self._undo_stack:
            return False
        self._redo_stack.append(deepcopy(self.to_dict()))
        snapshot = self._undo_stack.pop()
        self._restore_snapshot(snapshot)
        return True

    def redo(self):
        if not self._redo_stack:
            return False
        self._undo_stack.append(deepcopy(self.to_dict()))
        if len(self._undo_stack) > 50:
            self._undo_stack.pop(0)
        snapshot = self._redo_stack.pop()
        self._restore_snapshot(snapshot)
        return True

    def _restore_snapshot(self, snapshot):
        restored = Database.from_dict(snapshot)
        self.name = restored.name
        self.tables = restored.tables
            
    def table_exist(self, name):
        return name in self.tables
    
    def create_table(self, name, columns, units=None, constraints=None):
        if not isinstance(name, str) or not name:
            raise ValueError("Table names must be non-empty text.")
        if not self.table_exist(name):
            table = Table(name, columns, units, constraints)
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
            
        
    