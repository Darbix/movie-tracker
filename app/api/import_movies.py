from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.services.movie_import_service import import_xlsx


router = APIRouter(
    prefix="/api/import",
    tags=["import"],
)


DATA_FILE = Path("data/movie_database.xlsx")


@router.post("/movies")
def import_movies(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not DATA_FILE.exists():
        raise HTTPException(
            status_code=404,
            detail=f"File not found: {DATA_FILE}",
        )

    return import_xlsx(
        db,
        str(DATA_FILE),
        user_id=current_user.id,
    )

