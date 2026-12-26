"""Goodreads-compatible CSV export endpoint (active profile)."""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.goodreads_export import build_goodreads_csv
from app.routers.profiles import ProfileId

router = APIRouter(prefix="/export", tags=["export"])

DbSession = Annotated[Session, Depends(get_db)]


@router.get("/goodreads")
def export_goodreads(db: DbSession, profile_id: ProfileId):
    """Download the selected profile's library as a Goodreads-compatible CSV."""
    books = crud.list_all_books(db)
    content = build_goodreads_csv(books, profile_id=profile_id)
    timestamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    filename = f"bookshelf-goodreads-{timestamp}.csv"
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Content-Type-Options": "nosniff",
        },
    )
