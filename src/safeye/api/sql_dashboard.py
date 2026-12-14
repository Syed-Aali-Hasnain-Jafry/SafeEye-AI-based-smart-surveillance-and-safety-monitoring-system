
from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.safeye.database.sql_database import get_db
from src.safeye.database.models import (
    Camera,
    VideoSession,
    Person,
    Track,
    TrackObservation,
    Incident,
    Alert,
)


router = APIRouter(
    prefix="/dashboard",
    tags=["SQL Dashboard"],
)


@router.get("/summary")
def dashboard_summary(db: Session = Depends(get_db)):
    def count(model):
        return db.scalar(
            select(func.count()).select_from(model)
        ) or 0

    unread_alerts = db.scalar(
        select(func.count())
        .select_from(Alert)
        .where(Alert.is_read.is_(False))
    ) or 0

    return {
        "cameras": count(Camera),
        "video_sessions": count(VideoSession),
        "registered_persons": count(Person),
        "tracks": count(Track),
        "tracking_observations": count(TrackObservation),
        "incidents": count(Incident),
        "unread_alerts": unread_alerts,
        "database": "SQLite",
    }


@router.get("/sessions")
def list_video_sessions(db: Session = Depends(get_db)):
    sessions = db.scalars(
        select(VideoSession)
        .order_by(VideoSession.created_at.desc())
        .limit(50)
    ).all()

    return {
        "sessions": [
            {
                "video_id": session.id,
                "camera_id": session.camera_id,
                "filename": session.filename,
                "status": session.status,
                "frames_processed": session.frames_processed,
                "duration_seconds": session.duration_seconds,
            }
            for session in sessions
        ]
    }
