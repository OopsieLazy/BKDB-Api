"""API entry point: creates the FastAPI app and plugs every piece into it.

Start the server from the folder that CONTAINS app/:
    uvicorn app.main:app --reload
Then open http://127.0.0.1:8000/docs

This file stays short on purpose. Real work lives in the other modules.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import SessionLocal
from app.migrations import run_migrations
from app.routers import (
    authors,
    backup,
    books,
    covers,
    dewey,
    exports,
    imports,
    isbn,
    lookup,
    profiles,
    reading,
)
from app.routers import tags as tags_router
from app.seed import seed_dewey


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Startup and shutdown work.

    Everything before `yield` runs once when the server starts: bring the
    schema up to date with Alembic migrations, then seed the Dewey tables if
    empty. The old main.py did this on every request; here it happens once.
    """
    run_migrations()
    with SessionLocal() as db:
        seed_dewey(db)
    yield


app = FastAPI(title="Bookshelf API", version="0.1.0", lifespan=lifespan)

# Browsers treat the Vite dev server (localhost:5173) and this API
# (127.0.0.1:8000) as different sites and block cross-site calls by default.
# CORS names which frontend origins are allowed in; keep the list small.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# prefix="/api" + router "/books" = "/api/books". Keeping every route under
# /api lets the Vite dev proxy forward one prefix to this server.
app.include_router(books.router, prefix="/api")
app.include_router(backup.router, prefix="/api")
app.include_router(covers.router, prefix="/api")
app.include_router(tags_router.router, prefix="/api")
app.include_router(profiles.router, prefix="/api")
app.include_router(authors.router, prefix="/api")
app.include_router(dewey.router, prefix="/api")
app.include_router(isbn.router, prefix="/api")
app.include_router(lookup.router, prefix="/api")
app.include_router(reading.router, prefix="/api")
app.include_router(imports.router, prefix="/api")
app.include_router(exports.router, prefix="/api")


@app.get("/health", tags=["meta"])
def health() -> dict[str, str]:
    """Tiny liveness endpoint used by smoke checks and future hosting."""
    return {"status": "ok"}
