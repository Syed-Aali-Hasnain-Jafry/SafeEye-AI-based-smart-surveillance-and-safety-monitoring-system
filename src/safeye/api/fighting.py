
import re
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query

from src.safeye.incidents.fight_detector import FightDetector
from src.safeye.database.surveillance_store import SurveillanceStore


router = APIRouter(
    prefix="/fighting",
    tags=["Fighting Detection"],
)

ROOT = Path(__file__).resolve().parents[3]
UPLOADS = ROOT / "datasets" / "uploads"


@router.post("/analyze/{video_id}")
def analyze_fighting(
    video_id: str,
    max_seconds: int = Query(default=30, ge=1, le=120),
):
    if not re.fullmatch(r"[0-9a-f]{32}", video_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid video ID.",
        )

    video = next(
        (
            path
            for ext in (".mp4", ".avi")
            if (path := UPLOADS / f"{video_id}{ext}").is_file()
        ),
        None,
    )

    if video is None:
        raise HTTPException(
            status_code=404,
            detail="Uploaded video not found.",
        )

    db = SurveillanceStore()

    try:
        sessions = db.list_sessions()
        session = next(
            (s for s in sessions if s["video_id"] == video_id),
            None,
        )

        if session is None:
            raise HTTPException(
                status_code=404,
                detail="Video session is not registered.",
            )

        detector = FightDetector()
        result = detector.analyze(
            video,
            max_seconds=max_seconds,
        )

        existing = db.list_incidents(video_id)
        saved = []

        for event in result["events"]:
            # Avoid duplicating an already reported interval.
            duplicate = any(
                incident["incident_type"] == "fighting"
                and abs(
                    incident["timestamp_seconds"]
                    - event["start_seconds"]
                ) < 1.0
                for incident in existing
            )

            if duplicate:
                continue

            record = db.create_incident(
                video_id=video_id,
                camera_id=session["camera_id"],
                incident_type="fighting",
                timestamp_seconds=event["start_seconds"],
                participant_ids=[],
                confidence=event["confidence"],
                location=session["location"],
            )

            saved.append(record)
            existing.append(record["incident"])

        return {
            "video_id": video_id,
            "status": "completed",
            "frames_read": result["frames_read"],
            "samples_analyzed": result["samples_analyzed"],
            "candidate_events": result["events"],
            "saved_incidents": len(saved),
        }

    finally:
        db.close()
