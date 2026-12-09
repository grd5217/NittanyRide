
# hashes all passwords containing the HASH keyword
# all passwords entered at the beginning look like HASH_demo_fname
# some passwords were already hashed (entered after users were generated)
# those should not be rehashed

#DO NOT RUN THIS AGAIN UNLESS YOU ARE CERTAIN IT WILL NOT REHASH PREVIOUSLY HASHED PASSWORDS

"""
from db import get_db_connection
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

conn = get_db_connection()
cur = conn.cursor()

users = cur.execute('''
  select UserID, Password
  from User
  where Password like '%HASH%'
''').fetchall()

for user in users:
  hashed = generate_password_hash(user['Password'])

  cur.execute('''
    update User
    set Password = ?
    where UserID = ?
  ''', [hashed, user['UserID']])

  print('Hashed ' + user['UserID'])

conn.commit()
conn.close()
"""