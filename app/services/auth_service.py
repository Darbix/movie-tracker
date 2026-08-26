from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User


password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(
    password: str,
    hashed_password: str,
) -> bool:
    return password_hash.verify(
        password,
        hashed_password,
    )


def get_user_by_nickname(
    db: Session,
    nickname: str,
) -> User | None:
    return db.scalar(
        select(User).where(
            User.nickname == nickname
        )
    )


def authenticate_user(
    db: Session,
    nickname: str,
    password: str,
) -> User | None:
    user = get_user_by_nickname(
        db,
        nickname,
    )

    if user is None:
        return None

    if not verify_password(
        password,
        user.password_hash,
    ):
        return None

    return user

