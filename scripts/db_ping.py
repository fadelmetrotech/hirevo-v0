# scripts/db_ping.py
from sqlalchemy import text
from db import engine  # db.py is at project root

def main():
    with engine.connect() as conn:
        db, user, version = conn.execute(
            text("SELECT current_database(), current_user, version()")
        ).one()
        print("??? Connected")
        print("database:", db)
        print("user    :", user)
        print("version :", version.splitlines()[0])

if __name__ == "__main__":
    main()
