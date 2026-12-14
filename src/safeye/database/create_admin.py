
from getpass import getpass

from sqlalchemy import select

from src.safeye.api.security import hash_password
from src.safeye.database.models import User
from src.safeye.database.sql_database import SessionLocal


def main():
    email = input("Admin email: ").strip().lower()
    password = getpass("Admin password (12+ characters): ")
    confirmation = getpass("Confirm password: ")

    if not email or "@" not in email:
        raise ValueError("Enter a valid email address.")

    if password != confirmation:
        raise ValueError("Passwords do not match.")

    password_hash = hash_password(password)

    with SessionLocal() as db:
        existing = db.scalar(
            select(User).where(User.email == email)
        )

        if existing:
            print("This account already exists.")
            return

        admin = User(
            email=email,
            password_hash=password_hash,
            role="admin",
            active=True,
        )

        db.add(admin)
        db.commit()

        print("SAFEYE ADMIN ACCOUNT: CREATED")


if __name__ == "__main__":
    main()
