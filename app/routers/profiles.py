"""Local profiles: list/create/rename/delete and the shared profile-id check.

M4 local profiles have no passwords: the app stays local/loopback by default,
and each profile keeps its own reading entries and shelves while the book
catalogue stays shared. Every reading-aware endpoint accepts `profile_id`
(default 1) and this dependency turns a missing profile into a clear 404.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.models import DEFAULT_PROFILE_ID, Profile
from app.schemas import ProfileCreate, ProfileRead, ProfileUpdate

router = APIRouter(prefix="/profiles", tags=["profiles"])
DbSession = Annotated[Session, Depends(get_db)]


def get_profile_id(
    db: DbSession,
    profile_id: Annotated[
        int,
        Query(ge=1, description="Local profile whose reading data to use"),
    ] = DEFAULT_PROFILE_ID,
) -> int:
    """Validate the profile query parameter once for reading-aware routes."""
    if crud.get_profile(db, profile_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found",
        )
    return profile_id


ProfileId = Annotated[int, Depends(get_profile_id)]


def _load_profile_or_404(profile_id: int, db: Session) -> Profile:
    profile = crud.get_profile(db, profile_id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found",
        )
    return profile


@router.get("", response_model=list[ProfileRead])
def list_profiles(db: DbSession):
    """Return local profiles, default profile first."""
    return crud.list_profiles(db)


@router.post("", response_model=ProfileRead, status_code=status.HTTP_201_CREATED)
def create_profile(payload: ProfileCreate, db: DbSession):
    """Create a local profile (name only) and backfill default reading entries."""
    try:
        return crud.create_profile(db, payload.name)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc


@router.patch("/{profile_id}", response_model=ProfileRead)
def update_profile(profile_id: int, payload: ProfileUpdate, db: DbSession):
    """Rename a local profile; names are unique ignoring case."""
    profile = _load_profile_or_404(profile_id, db)
    try:
        return crud.update_profile(db, profile, payload.name)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc


@router.delete("/{profile_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_profile(profile_id: int, db: DbSession) -> None:
    """Delete a custom profile and its reading data; the default profile stays."""
    profile = _load_profile_or_404(profile_id, db)
    try:
        crud.delete_profile(db, profile)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
