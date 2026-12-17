from database import connect_db

db = connect_db()

if db:
    print("Database is Ready to work!")
    db.close()