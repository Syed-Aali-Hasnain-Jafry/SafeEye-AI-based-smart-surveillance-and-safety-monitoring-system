
from pathlib import Path
from uuid import uuid4

from sqlalchemy import select
from tinydb import TinyDB

from src.safeye.database.init_db import initialize_database
from src.safeye.database.sql_database import SessionLocal
from src.safeye.database.models import (
    Camera,
    Person,
    Track,
    TrackObservation,
    VideoSession,
)


ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data"


def read_table(path, table_name):
    if not path.is_file():
        return []

    db = TinyDB(path)
    try:
        if table_name not in db.tables():
            return []
        return db.table(table_name).all()
    finally:
        db.close()


def migrate():
    initialize_database()

    old_tracking = DATA / "safeye_tracking.json"
    old_surveillance = DATA / "safeye_surveillance.json"

    observations = read_table(old_tracking, "tracks")
    old_sessions = read_table(old_surveillance, "sessions")
    old_links = read_table(old_surveillance, "track_links")

    print("\nExisting TinyDB records")
    print("Sessions:", len(old_sessions))
    print("Track links:", len(old_links))
    print("Observations:", len(observations))

    sessions_by_id = {
        str(row["video_id"]): row
        for row in old_sessions
    }

    link_lookup = {
        (
            str(row["video_id"]),
            int(row["track_id"]),
        ): row
        for row in old_links
    }

    counts = {
        "sessions": 0,
        "persons": 0,
        "tracks": 0,
        "observations": 0,
    }

    with SessionLocal() as db:
        try:
            def ensure_session(video_id, camera_name):
                session = db.get(VideoSession, video_id)
                if session is not None:
                    return session

                metadata = sessions_by_id.get(video_id, {})
                name = str(
                    metadata.get("camera_id")
                    or camera_name
                    or "uploaded_video_01"
                )
                location = str(
                    metadata.get("location")
                    or "Unknown"
                )

                camera = db.scalar(
                    select(Camera).where(
                        Camera.name == name,
                        Camera.location == location,
                    )
                )

                if camera is None:
                    camera = Camera(
                        name=name,
                        location=location,
                    )
                    db.add(camera)
                    db.flush()

                session = VideoSession(
                    id=video_id,
                    camera_id=camera.id,
                    filename=str(
                        metadata.get("filename")
                        or f"{video_id}.mp4"
                    ),
                    status=str(
                        metadata.get("status", "imported")
                    ),
                    frames_processed=int(
                        metadata.get("frames_processed") or 0
                    ),
                    duration_seconds=float(
                        metadata.get("duration_seconds") or 0
                    ),
                )

                db.add(session)
                db.flush()
                counts["sessions"] += 1
                return session

            def ensure_person(video_id, track_id):
                old_link = link_lookup.get(
                    (video_id, track_id)
                )
                old_person_id = (
                    old_link.get("person_id")
                    if old_link else None
                )

                if old_person_id:
                    person = db.scalar(
                        select(Person).where(
                            Person.display_id == str(old_person_id)
                        )
                    )
                    if person is not None:
                        return person

                else:
                    old_person_id = (
                        f"P-{uuid4().hex[:12].upper()}"
                    )

                person = Person(
                    display_id=str(old_person_id),
                    identity_status="provisional",
                )
                db.add(person)
                db.flush()

                counts["persons"] += 1
                return person

            def ensure_track(video_id, track_id):
                track = db.scalar(
                    select(Track).where(
                        Track.session_id == video_id,
                        Track.local_track_id == track_id,
                    )
                )
                if track is not None:
                    return track

                person = ensure_person(video_id, track_id)

                track = Track(
                    session_id=video_id,
                    local_track_id=track_id,
                    person_id=person.id,
                    match_status="imported",
                )

                db.add(track)
                db.flush()

                counts["tracks"] += 1
                return track

            # Import registered sessions first.
            for row in old_sessions:
                ensure_session(
                    str(row["video_id"]),
                    row.get("camera_id"),
                )

            # Preserve tracks even when a session has
            # no frame-level observations.
            for row in old_links:
                video_id = str(row["video_id"])
                track_id = int(row["track_id"])

                ensure_session(
                    video_id,
                    row.get("camera_id"),
                )
                ensure_track(video_id, track_id)

            # Import frame-level observations.
            for row in observations:
                video_id = str(row["video_id"])
                track_id = int(row["track_id"])
                frame_number = int(row["frame_number"])
                timestamp = float(
                    row["timestamp_seconds"]
                )

                ensure_session(
                    video_id,
                    row.get("camera_id"),
                )

                track = ensure_track(video_id, track_id)

                existing = db.scalar(
                    select(TrackObservation).where(
                        TrackObservation.track_id == track.id,
                        TrackObservation.frame_number == frame_number,
                    )
                )

                if existing is None:
                    db.add(
                        TrackObservation(
                            track_id=track.id,
                            frame_number=frame_number,
                            timestamp_seconds=timestamp,
                            confidence=float(
                                row["confidence"]
                            ),
                            bbox=row["bbox"],
                        )
                    )
                    counts["observations"] += 1

                if (
                    track.first_seen_seconds is None
                    or timestamp < track.first_seen_seconds
                ):
                    track.first_seen_seconds = timestamp

                if (
                    track.last_seen_seconds is None
                    or timestamp > track.last_seen_seconds
                ):
                    track.last_seen_seconds = timestamp

            db.commit()

        except Exception:
            db.rollback()
            raise

    print("\nNEW SQL RECORDS")
    for name, count in counts.items():
        print(f"{name}: {count}")

    print("\nSAFEYE SQL MIGRATION: PASS")


if __name__ == "__main__":
    migrate()
