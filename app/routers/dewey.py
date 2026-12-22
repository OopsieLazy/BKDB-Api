"""The /api/dewey endpoint: the full classification tree in one call.

Shape:
  [{"id": 500, "code": "500", "label": "Science",
    "divisions": [{"id": 510, "code": "510", "label": "Mathematics", ...}, ...]}, ...]

The React form uses this to fill its "choose a division" dropdown.
"""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.schemas import DeweyClassRead

router = APIRouter(prefix="/dewey", tags=["dewey"])

DbSession = Annotated[Session, Depends(get_db)]


@router.get("", response_model=list[DeweyClassRead])
def list_dewey_classes(db: DbSession):
    """All ten classes, each with its ten divisions nested inside."""
    return crud.list_dewey_classes(db)
