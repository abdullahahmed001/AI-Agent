from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from ai_agent.auth import hash_password, verify_password
from ai_agent.models import User


def create_user(db: Session, username: str, password: str) -> User:
    normalized = username.strip().lower()
    existing = db.scalar(select(User).where(User.username == normalized))
    if existing is not None:
        raise ValueError("Username already exists")

    user = User(username=normalized, password_hash=hash_password(password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_user(db: Session, username: str) -> User | None:
    normalized = username.strip().lower()
    return db.scalar(select(User).where(User.username == normalized))


def authenticate_user(db: Session, username: str, password: str) -> User | None:
    user = get_user(db, username)
    if user is None:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user
