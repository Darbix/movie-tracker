from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.user import User
from app.services.auth_service import (
    authenticate_user,
    hash_password,
)


router = APIRouter(tags=["auth"])


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    templates = request.app.state.templates

    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={
            "error": None,
        },
    )


@router.post("/login")
def login(
    request: Request,
    nickname: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    user = authenticate_user(
        db,
        nickname.strip(),
        password,
    )

    if user is None:
        templates = request.app.state.templates

        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "error": "Invalid nickname or password.",
            },
            status_code=401,
        )

    request.session["user_id"] = user.id

    return RedirectResponse(
        url="/movies",
        status_code=303,
    )


@router.get("/register", response_class=HTMLResponse)
def register_page(request: Request):
    templates = request.app.state.templates

    return templates.TemplateResponse(
        request=request,
        name="register.html",
        context={
            "error": None,
        },
    )


@router.post("/register")
def register(
    request: Request,
    nickname: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    nickname = nickname.strip()

    if not nickname:
        return request.app.state.templates.TemplateResponse(
            request=request,
            name="register.html",
            context={
                "error": "Nickname cannot be empty.",
            },
            status_code=400,
        )

    if len(nickname) > 50:
        return request.app.state.templates.TemplateResponse(
            request=request,
            name="register.html",
            context={
                "error": "Nickname is too long.",
            },
            status_code=400,
        )

    if len(password) < 6:
        return request.app.state.templates.TemplateResponse(
            request=request,
            name="register.html",
            context={
                "error": "Password must be at least 6 characters.",
            },
            status_code=400,
        )

    existing_user = db.scalar(
        select(User).where(
            User.nickname == nickname
        )
    )

    if existing_user is not None:
        return request.app.state.templates.TemplateResponse(
            request=request,
            name="register.html",
            context={
                "error": "That nickname is already taken.",
            },
            status_code=400,
        )

    user = User(
        nickname=nickname,
        password_hash=hash_password(password),
    )

    db.add(user)

    try:
        db.commit()
        db.refresh(user)

    except IntegrityError:
        db.rollback()

        return request.app.state.templates.TemplateResponse(
            request=request,
            name="register.html",
            context={
                "error": "That nickname is already taken.",
            },
            status_code=400,
        )

    # Log the new user in immediately.
    request.session["user_id"] = user.id

    return RedirectResponse(
        url="/movies",
        status_code=303,
    )


@router.post("/logout")
def logout(request: Request):
    request.session.clear()

    return RedirectResponse(
        url="/login",
        status_code=303,
    )

