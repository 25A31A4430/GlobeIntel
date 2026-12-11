import os

from sqlalchemy import select

from app.database import Base, SessionLocal, engine
from app.models.user import User
from app.services.auth import hash_password


def main() -> None:
    email = os.getenv("DEMO_EMAIL", "").strip().lower()
    password = os.getenv("DEMO_PASSWORD", "")
    if not email or len(password) < 10:
        raise SystemExit("Set DEMO_EMAIL and a DEMO_PASSWORD of at least 10 characters in backend/.env.")

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        existing = db.scalar(select(User).where(User.email == email))
        if existing is not None:
            print(f"Demo account already exists for {email}.")
            return
        db.add(
            User(
                email=email,
                name=os.getenv("DEMO_NAME", "GlobeIntel Demo"),
                city=os.getenv("DEMO_CITY", "Mumbai"),
                password_hash=hash_password(password),
            )
        )
        db.commit()
    print(f"Created demo account for {email}. Password was not printed.")


if __name__ == "__main__":
    main()
