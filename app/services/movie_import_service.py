from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse
import re

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.movie import Movie
from app.models.user_movie import UserMovie

REQUIRED_COLUMNS = {
    "title",
    "own_r",
    "csfd_r",
    "avg_r",
    "genre",
    "type",
    "last_seen",
    "csfd_url",
    "tmdb_url",
}


def _clean_string(value) -> str | None:
    """Convert an Excel cell to a clean string or None."""
    if pd.isna(value):
        return None

    value = str(value).strip()

    if not value:
        return None

    return value


def _parse_rating(value) -> int | None:
    """
    Convert ratings such as:
        65%   -> 65
        65    -> 65
        0.65  -> 65
        None  -> None
    """
    if pd.isna(value):
        return None

    if isinstance(value, str):
        value = value.strip()

        if not value:
            return None

        if value.endswith("%"):
            value = value[:-1].strip()

        try:
            return int(float(value))
        except ValueError as exc:
            raise ValueError(
                f"Invalid rating value: {value!r}"
            ) from exc

    numeric_value = float(value)

    if 0 <= numeric_value <= 1:
        numeric_value *= 100

    return round(numeric_value)


def _parse_date(value):
    """Parse dates such as '3.4.2026' into datetime.date."""
    if pd.isna(value):
        return None

    if isinstance(value, datetime):
        return value.date()

    # pandas Timestamp
    if hasattr(value, "date"):
        return value.date()

    value = str(value).strip()

    if not value:
        return None

    try:
        return datetime.strptime(value, "%d.%m.%Y").date()
    except ValueError as exc:
        raise ValueError(
            f"Invalid date value: {value!r}. "
            "Expected format DD.MM.YYYY."
        ) from exc


def _parse_tmdb_id(tmdb_url: str | None) -> int | None:
    """
    Extract the TMDB ID from a TMDB URL.

    Examples:
        https://www.themoviedb.org/movie/1234731-anaconda
            -> 1234731

        https://www.themoviedb.org/tv/117648-clarkson-s-farm
            -> 117648

        None / empty
            -> None
    """
    if not tmdb_url:
        return None

    parsed_url = urlparse(tmdb_url)

    if parsed_url.netloc.lower() not in {
        "www.themoviedb.org",
        "themoviedb.org",
    }:
        raise ValueError(
            f"Invalid TMDB URL: {tmdb_url!r}. "
            "Expected a URL from themoviedb.org."
        )

    match = re.match(
        r"^/(?:movie|tv)/(\d+)(?:-|/|$)",
        parsed_url.path,
    )

    if match is None:
        raise ValueError(
            f"Could not extract TMDB ID from URL: {tmdb_url!r}. "
            "Expected format https://www.themoviedb.org/movie/<id>-... "
            "or https://www.themoviedb.org/tv/<id>-..."
        )

    return int(match.group(1))


def _find_existing_movie(
    db: Session,
    title: str,
) -> Movie | None:
    """
    Find an existing movie by title.

    en_title is intentionally ignored for now because it will
    eventually be populated from TMDB.
    """
    return db.scalar(
        select(Movie).where(Movie.title == title)
    )


def _parse_genres(value) -> list[str] | None:
    if pd.isna(value):
        return None

    value = str(value).strip()

    if not value:
        return None

    genres = [
        genre.strip()
        for genre in value.split(",")
        if genre.strip()
    ]

    return genres or None


def _find_existing_movie(
    db: Session,
    tmdb_id: int | None,
    title: str,
) -> Movie | None:

    if tmdb_id is not None:
        movie = db.scalar(
            select(Movie).where(
                Movie.tmdb_id == tmdb_id
            )
        )

        if movie is not None:
            return movie

    return db.scalar(
        select(Movie).where(
            Movie.title == title
        )
    )


def import_xlsx(
    db: Session,
    file_path: str,
    user_id: int,
) -> dict:
    """
    Import movies from an Excel file into the database.

    Existing movies are updated based on title.
    New movies are inserted.

    en_title is intentionally ignored.

    tmdb_id is extracted from tmdb_url when tmdb_url is present.

    Returns import statistics.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    if path.suffix.lower() not in {".xlsx", ".xls"}:
        raise ValueError(
            f"Unsupported file type: {path.suffix}. "
            "Expected .xlsx or .xls."
        )

    try:
        dataframe = pd.read_excel(path)
    except Exception as exc:
        raise ValueError(
            f"Could not read Excel file {path}: {exc}"
        ) from exc

    # Normalize column names.
    dataframe.columns = [
        str(column).strip().lower()
        for column in dataframe.columns
    ]

    missing_columns = REQUIRED_COLUMNS - set(dataframe.columns)

    if missing_columns:
        raise ValueError(
            "Excel file is missing required columns: "
            + ", ".join(sorted(missing_columns))
        )

    created = 0
    updated = 0
    skipped = 0

    try:
        for row_number, row in dataframe.iterrows():
            title = _clean_string(row["title"])
        
            if title is None:
                skipped += 1
                continue
        
            tmdb_url = _clean_string(row["tmdb_url"])
            tmdb_id = _parse_tmdb_id(tmdb_url)
    
            movie = _find_existing_movie(
                db,
                tmdb_id=tmdb_id,
                title=title,
            )
            
            if movie is None:
                movie = Movie(
                    title=title,
                    #en_title=en_title,
                    csfd_rating=_parse_rating(row["csfd_r"]),
                    type=_clean_string(row["type"]),
                    csfd_url=_clean_string(row["csfd_url"]),
                    tmdb_url=_clean_string(row["tmdb_url"]),
                    tmdb_id=tmdb_id,
                )
            
                db.add(movie)
                db.flush()
            
                created += 1
            
            else:
                # Update shared metadata only.
                movie.title = title
                movie.csfd_rating = _parse_rating(row["csfd_r"])
                movie.type = _clean_string(row["type"])
                movie.csfd_url = _clean_string(row["csfd_url"])
                movie.tmdb_url = _clean_string(row["tmdb_url"])
            
            user_movie = db.scalar(
                select(UserMovie).where(
                    UserMovie.user_id == user_id,
                    UserMovie.movie_id == movie.id,
                )
            )

            if user_movie is None:
                user_movie = UserMovie(
                    user_id=user_id,
                    movie_id=movie.id,
                    own_rating=_parse_rating(row["own_r"]),
                    last_seen=_parse_date(row["last_seen"]),
                    own_genres=_parse_genres(row["genre"]),
                )
            
                db.add(user_movie)
            
            else:
                user_movie.own_rating = _parse_rating(row["own_r"])
                user_movie.last_seen = _parse_date(row["last_seen"])
                user_movie.own_genres = _parse_genres(row["genre"])
            
        db.commit()

    except Exception:
        db.rollback()
        raise

    return {
        "status": "success",
        "file": str(path),
        "total_rows": len(dataframe),
        "created": created,
        "updated": updated,
        "skipped": skipped,
    }

