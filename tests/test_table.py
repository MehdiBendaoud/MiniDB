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
            
    
    
class TestDelete(unittest.TestCase):
    def setUp(self):
        self.table = Table("students", [("id", int), ("name", str), ("age", int)])
        self.table.insert([1, "Ali", 20])
        self.table.insert([2, "Sara", 22])
        self.table.insert([3, "Omar", 20])

    def test_delete_by_index_removes_correct_row(self):
        self.table.delete(index=1)
        self.assertEqual(len(self.table.rows), 2)
        self.assertEqual(self.table.rows[0], [2, "Sara", 22])

    def test_delete_by_index_returns_one(self):
        self.assertEqual(self.table.delete(index=2), 1)

    def test_delete_index_zero_raises(self):
        with self.assertRaises(ValueError):
            self.table.delete(index=0)

    def test_delete_index_too_large_raises(self):
        with self.assertRaises(ValueError):
            self.table.delete(index=99)

    def test_delete_by_condition_removes_matching_rows(self):
        count = self.table.delete(condition=lambda row: row["age"] == 20)
        self.assertEqual(count, 2)
        self.assertEqual(self.table.rows, [[2, "Sara", 22]])

    def test_delete_condition_matching_nothing(self):
        count = self.table.delete(condition=lambda row: row["age"] > 100)
        self.assertEqual(count, 0)
        self.assertEqual(len(self.table.rows), 3)

    def test_delete_without_arguments_raises(self):
        with self.assertRaises(ValueError):
            self.table.delete()

    def test_delete_with_both_arguments_raises(self):
        with self.assertRaises(ValueError):
            self.table.delete(condition=lambda row: True, index=1)
        self.assertEqual(len(self.table.rows), 3)
        
        
        
            
    
            
    
            
            
    
        
        
        
    
    