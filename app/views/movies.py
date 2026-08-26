from fastapi import APIRouter, Depends, Request, HTTPException
from fastapi.responses import HTMLResponse
from sqlalchemy import select, and_
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.core.database import get_db
from app.models.movie import Movie
from app.models.user import User
from app.models.user_movie import UserMovie


router = APIRouter()


@router.get("/movies", response_class=HTMLResponse)
def movies_page(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = db.execute(
        select(Movie, UserMovie)
        .outerjoin(
            UserMovie,
            and_(
                UserMovie.movie_id == Movie.id,
                UserMovie.user_id == current_user.id,
            ),
        )
        .order_by(Movie.title)
    ).all()

    movies = [
        {
            "movie": movie,
            "user_movie": user_movie, # Will be None if current_user has no entry
        }
        for movie, user_movie in result
    ]

    templates = request.app.state.templates

    return templates.TemplateResponse(
        request=request,
        name="movies.html",
        context={
            "user": current_user,
            "movies": movies,
        },
    )


@router.get("/movies/{movie_id}", response_class=HTMLResponse)
def movie_detail_page(
    request: Request,
    movie_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Load movie and (optional) user-specific row
    result = db.execute(
        select(Movie, UserMovie)
        .outerjoin(
            UserMovie,
            and_(
                UserMovie.movie_id == Movie.id,
                UserMovie.user_id == current_user.id,
            ),
        )
        .where(Movie.id == movie_id)
    ).first()

    if not result:
        raise HTTPException(status_code=404, detail="Movie not found")

    movie, user_movie = result

    templates = request.app.state.templates

    return templates.TemplateResponse(
        request=request,
        name="movie_detail.html",
        context={
            "user": current_user,
            "movie": movie,
            "user_movie": user_movie,
        },
    )
