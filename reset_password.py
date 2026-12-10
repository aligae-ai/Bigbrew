"""Reset user password: python reset_password.py admin new_password"""
import sqlite3
import sys
from pathlib import Path
from werkzeug.security import generate_password_hash

if len(sys.argv) != 3:
    sys.exit("Gamit: python reset_password.py <username> <new_password>")
db = sqlite3.connect(Path(__file__).resolve().parent / "bigbrew.db")
cur = db.execute("UPDATE users SET password_hash=? WHERE username=?",
                 (generate_password_hash(sys.argv[2]), sys.argv[1]))
db.commit()
print("Password has been changed." if cur.rowcount else "No user found with that username.")
