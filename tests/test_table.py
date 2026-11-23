import unittest

from table import Table
from errors import ColumnError, TypeMismatchError

class TestTable(unittest.TestCase):
    def setUp(self):
        self.columns = [
                        ("id", int),
                        ("name", str),
                        ("age", int)
                       ]
        
        self.table = Table("users", self.columns)
        
    def test_initialization(self):
        self.assertEqual(self.table.name, "users")
        self.assertEqual(self.table.columns, self.columns)
        self.assertEqual(self.table.rows, [])
      
        
    def test_insert_valid_row(self):
        self.table.insert([1, "Alice", 25])
        
        self.assertEqual(len(self.table.rows), 1)
        self.assertEqual(self.table.rows[0], [1, "Alice", 25])
        
    
    def test_insert_wrong_type(self):
        with self.assertRaises(TypeMismatchError):
            self.table.insert([1, "Alice", "twenty"])
            
    def test_insert_wrong_numbre_of_values(self):
        with self.assertRaises(ColumnError):
            self.table.insert([1, "Alice"])
            
    
            
    
            
            
    
        
        
        
    
    