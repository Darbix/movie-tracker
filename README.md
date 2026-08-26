# movie-tracker


## Project Setup

### Configure environment variables
```
cp .env.example .env
```

### Start backend services
```
docker compose up --build
```

### Run database migrations for the first time
```
docker compose run --rm app alembic revision --autogenerate -m "create movies table"
```
