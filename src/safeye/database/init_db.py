
from sqlalchemy import inspect

from src.safeye.database.sql_database import Base, engine

# Import models so SQLAlchemy registers every table.
from src.safeye.database import models  # noqa: F401


def initialize_database():
    Base.metadata.create_all(bind=engine)

    inspector = inspect(engine)
    tables = sorted(inspector.get_table_names())

    print("=" * 45)
    print("SAFEYE SQL DATABASE INITIALIZATION")
    print("=" * 45)

    for table in tables:
        print("CREATED / VERIFIED:", table)

    print("\nTotal tables:", len(tables))

    expected = set(Base.metadata.tables.keys())
    assert expected.issubset(set(tables))

    print("SAFEYE SQL SCHEMA: PASS")


if __name__ == "__main__":
    initialize_database()
