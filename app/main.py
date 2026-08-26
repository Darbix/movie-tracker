from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from fastapi.templating import Jinja2Templates

# from app.api import auth, import_movies, web
from app.api import import_movies
from app.views import auth, movies


app = FastAPI(
    title="Movie Tracker",
    version="0.1.0",
)


app.add_middleware(
    SessionMiddleware,
    secret_key="dev-only-change-this-later",
)


templates = Jinja2Templates(
    directory="app/templates",
)

app.state.templates = templates


app.mount(
    "/static",
    StaticFiles(directory="app/static"),
    name="static",
)


app.include_router(auth.router)
app.include_router(movies.router)
app.include_router(import_movies.router)


@app.get("/health")
def health():
    return {"status": "ok"}

