class MiniDBError(Exception):
    """Base class for all MiniDB errors."""
    pass

class ColumnError(MiniDBError):
    """Raised when there is an error related to columns."""
    pass

class TypeMismatchError(MiniDBError):
    """Raised when there is a type mismatch error."""
    pass

class TableNotFoundError(MiniDBError):
    """Raised when a specified table is not found."""
    pass

class TableExistsError(MiniDBError):
    """Raised when trying to create a table that already exists."""
    pass    

class CommandSyntaxError(MiniDBError):
    """Raised when there is a syntax error in a command."""
    pass

class StorageError(MiniDBError):
    """Raised when there is a storage error."""
    pass