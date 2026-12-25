"""Shared library tags: list tags currently in use for filters."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.schemas import TagRead

router = APIRouter(prefix="/tags", tags=["tags"])
DbSession = Annotated[Session, Depends(get_db)]


@router.get("", response_model=list[TagRead])
def list_tags(db: DbSession):
    """Return tags attached to at least one book, sorted alphabetically."""
    return crud.list_tags(db)
