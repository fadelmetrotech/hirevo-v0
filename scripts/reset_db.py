# scripts/reset_db.py
from db import engine, Base

if __name__ == "__main__":
    print("Dropping all tables ???")
    Base.metadata.drop_all(bind=engine)
    print("Creating tables ???")
    Base.metadata.create_all(bind=engine)
    print("??? DB reset complete.")
