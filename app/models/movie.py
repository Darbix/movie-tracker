from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Movie(Base):
    __tablename__ = "movies"

    __table_args__ = (
        UniqueConstraint(
            "tmdb_id",
            name="uq_movie_tmdb_id",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    # Shared movie metadata
    title: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )

    en_title: Mapped[str | None] = mapped_column(
        String(500),
    )

    type: Mapped[str | None] = mapped_column(
        String(50),
    )

    csfd_rating: Mapped[int | None] = mapped_column(
        Integer,
    )

    csfd_url: Mapped[str | None] = mapped_column(
        Text,
    )

    tmdb_url: Mapped[str | None] = mapped_column(
        Text,
    )

    tmdb_id: Mapped[int | None] = mapped_column(
        Integer,
    )

    # Genres maintained by TMDB.
    tmdb_genres: Mapped[list[str] | None] = mapped_column(
        JSONB,
    )

    # Raw TMDB response.
    tmdb_data: Mapped[dict | None] = mapped_column(
        JSONB,
    )

    tmdb_updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    user_movies: Mapped[list["UserMovie"]] = relationship(
        back_populates="movie",
        cascade="all, delete-orphan",
    )

