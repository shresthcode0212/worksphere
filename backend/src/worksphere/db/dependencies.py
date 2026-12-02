from collections.abc import Generator

from sqlalchemy.orm import Session

from worksphere.db.session import SessionLocal


def get_db() -> Generator[Session]:
    """Provide a database session for a request."""

    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
