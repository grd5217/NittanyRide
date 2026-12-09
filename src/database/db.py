import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATABASE_PATH = os.path.join(
  BASE_DIR, 
  'database', 
  'NewNittanyRide.db'
)

def get_db_connection():
  connection = sqlite3.connect(DATABASE_PATH, timeout=15)

  connection.row_factory = sqlite3.Row

  connection.execute("PRAGMA foreign_keys = ON")
  connection.execute("PRAGMA busy_timeout = 15000")

  return connection
