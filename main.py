from database import Database
from shell import run_shell

if __name__ == "__main__":
    db = Database("minidb")
    run_shell(db)