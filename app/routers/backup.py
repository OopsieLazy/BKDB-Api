"""Download a full local backup archive (SQLite DB + local covers)."""

from fastapi import APIRouter, HTTPException, Response, status

from app.backup import create_backup_bytes

router = APIRouter(prefix="/backup", tags=["backup"])


@router.get("")
def download_backup():
    """Return a ZIP of the consistent SQLite snapshot, manifest, and covers.

    Contains all profiles/reading data/private notes: keep the download
    private. Restore with `scripts/restore_backup.py` while the server is down.
    """
    try:
        content, filename = create_backup_bytes()
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No database file exists to back up yet.",
        ) from exc
    except (OSError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not create a backup archive.",
        ) from exc
    return Response(
        content=content,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
