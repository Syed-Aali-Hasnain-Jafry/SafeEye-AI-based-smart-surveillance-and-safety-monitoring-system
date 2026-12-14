
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.safeye.database.models import (
    Camera,
    Person,
    Track,
    TrackObservation,
    VideoSession,
)


class SurveillanceRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_or_create_camera(self, name, location):
        camera = self.db.scalar(
            select(Camera).where(
                Camera.name == name,
                Camera.location == location,
            )
        )

        if camera is None:
            camera = Camera(name=name, location=location)
            self.db.add(camera)
            self.db.flush()

        return camera

    def create_video_session(
        self, video_id, camera_id, filename
    ):
        existing = self.db.get(VideoSession, video_id)

        if existing is not None:
            return existing

        session = VideoSession(
            id=video_id,
            camera_id=camera_id,
            filename=filename,
            status="uploaded",
            started_at=datetime.now(timezone.utc),
        )

        self.db.add(session)
        self.db.flush()
        return session

    def get_or_create_track(
        self, session_id, local_track_id
    ):
        track = self.db.scalar(
            select(Track).where(
                Track.session_id == session_id,
                Track.local_track_id == local_track_id,
            )
        )

        if track is not None:
            return track

        # New provisional person record.
        # Cross-video matching is NOT assumed.
        person = Person(
            display_id=(
                f"P-{__import__('uuid').uuid4().hex[:12].upper()}"
            ),
            identity_status="provisional",
        )

        self.db.add(person)
        self.db.flush()

        track = Track(
            session_id=session_id,
            local_track_id=local_track_id,
            person_id=person.id,
            match_status="new",
        )

        self.db.add(track)
        self.db.flush()

        return track

    def save_observation(
        self,
        track,
        frame_number,
        timestamp_seconds,
        confidence,
        bbox,
    ):
        existing = self.db.scalar(
            select(TrackObservation).where(
                TrackObservation.track_id == track.id,
                TrackObservation.frame_number == frame_number,
            )
        )

        if existing is not None:
            return existing

        observation = TrackObservation(
            track_id=track.id,
            frame_number=frame_number,
            timestamp_seconds=timestamp_seconds,
            confidence=confidence,
            bbox=bbox,
        )

        self.db.add(observation)

        if (
            track.first_seen_seconds is None
            or timestamp_seconds < track.first_seen_seconds
        ):
            track.first_seen_seconds = timestamp_seconds

        if (
            track.last_seen_seconds is None
            or timestamp_seconds > track.last_seen_seconds
        ):
            track.last_seen_seconds = timestamp_seconds

        self.db.flush()
        return observation

    def commit(self):
        self.db.commit()
