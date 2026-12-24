"""Goodreads CSV import endpoint with safe preview (dry-run) default."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.goodreads_import import MAX_CSV_BYTES, import_goodreads_csv
from app.routers.profiles import ProfileId
from app.schemas import ImportReport

router = APIRouter(prefix="/import", tags=["import"])

DbSession = Annotated[Session, Depends(get_db)]


@router.post("/goodreads", response_model=ImportReport)
def import_goodreads(
    db: DbSession,
    profile_id: ProfileId,
    file: UploadFile = File(...),
    dry_run: Annotated[bool, Query(description="Validate/preview only when true")] = True,
    division_id: Annotated[int, Query(ge=0, le=990)] = 0,
    collection: Annotated[str | None, Query(max_length=80)] = None,
):
    """Upload a Goodreads Export Library CSV.

    Defaults to `dry_run=true` (preview + per-row errors/warnings, no writes);
    the client must explicitly send `dry_run=false` to import. Upload size is
    capped at 5 MB and new books use the chosen default Dewey division.
    """
    if crud.get_division(db, division_id) is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Dewey division {division_id} does not exist",
        )
    raw = file.file.read(MAX_CSV_BYTES + 1)
    if len(raw) > MAX_CSV_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="CSV file must be 5 MB or smaller.",
        )
    clean_collection = " ".join(collection.split()) if collection else None
    try:
        return import_goodreads_csv(
            db,
            raw,
            dry_run=dry_run,
            division_id=division_id,
            collection=clean_collection,
            profile_id=profile_id,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc
