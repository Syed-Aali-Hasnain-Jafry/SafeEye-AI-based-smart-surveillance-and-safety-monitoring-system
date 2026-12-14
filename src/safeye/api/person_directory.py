
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.safeye.database.sql_database import get_db
from src.safeye.database.models import Person, Track


router = APIRouter(
    prefix="/directory",
    tags=["Person Directory"],
)


@router.get("/persons")
def list_persons(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    statement = (
        select(
            Person.id,
            Person.display_id,
            Person.identity_status,
            Person.created_at,
            func.count(Track.id).label("track_count"),
        )
        .outerjoin(Track, Track.person_id == Person.id)
        .group_by(
            Person.id,
            Person.display_id,
            Person.identity_status,
            Person.created_at,
        )
        .order_by(Person.created_at.desc())
        .limit(limit)
    )

    rows = db.execute(statement).all()

    total = db.scalar(
        select(func.count()).select_from(Person)
    ) or 0

    return {
        "total": total,
        "persons": [
            {
                "id": row.id,
                "display_id": row.display_id,
                "identity_status": row.identity_status,
                "track_count": row.track_count,
                "created_at": (
                    row.created_at.isoformat()
                    if row.created_at else None
                ),
            }
            for row in rows
        ],
    }


@router.get("/persons/{person_id}/history")
def person_history(
    person_id: str,
    db: Session = Depends(get_db),
):
    person = db.scalar(
        select(Person).where(
            (Person.id == person_id)
            | (Person.display_id == person_id)
        )
    )

    if person is None:
        from fastapi import HTTPException
        raise HTTPException(404, "Person not found")

    tracks = db.scalars(
        select(Track)
        .where(Track.person_id == person.id)
    ).all()

    return {
        "person_id": person.display_id,
        "identity_status": person.identity_status,
        "tracks": [
            {
                "session_id": track.session_id,
                "local_track_id": track.local_track_id,
                "first_seen_seconds": track.first_seen_seconds,
                "last_seen_seconds": track.last_seen_seconds,
                "match_status": track.match_status,
            }
            for track in tracks
        ],
    }
