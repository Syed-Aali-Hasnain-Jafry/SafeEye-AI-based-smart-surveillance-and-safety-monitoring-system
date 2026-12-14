
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from src.safeye.database.sql_database import Base


def now_utc():
    return datetime.now(timezone.utc)


def new_id():
    return uuid4().hex


class User(Base):
    __tablename__ = "users"

    id = Column(String(32), primary_key=True, default=new_id)
    email = Column(String(255), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(30), nullable=False, default="operator")
    active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), default=now_utc)


class Camera(Base):
    __tablename__ = "cameras"

    id = Column(String(32), primary_key=True, default=new_id)
    name = Column(String(100), nullable=False)
    location = Column(String(255), nullable=False)
    source_type = Column(String(30), default="uploaded_video")
    enabled = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=now_utc)

    sessions = relationship("VideoSession", back_populates="camera")


class VideoSession(Base):
    __tablename__ = "video_sessions"

    id = Column(String(32), primary_key=True, default=new_id)
    camera_id = Column(
        String(32), ForeignKey("cameras.id"), nullable=False
    )
    filename = Column(String(255), nullable=False)
    status = Column(String(30), default="uploaded")
    started_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=now_utc)
    duration_seconds = Column(Float, default=0.0)
    frames_processed = Column(Integer, default=0)

    camera = relationship("Camera", back_populates="sessions")
    tracks = relationship("Track", back_populates="session")
    incidents = relationship("Incident", back_populates="session")


class Person(Base):
    __tablename__ = "persons"

    id = Column(String(32), primary_key=True, default=new_id)
    display_id = Column(String(40), unique=True, nullable=False)
    identity_status = Column(String(30), default="provisional")
    created_at = Column(DateTime(timezone=True), default=now_utc)

    tracks = relationship("Track", back_populates="person")


class Track(Base):
    __tablename__ = "tracks"

    id = Column(String(32), primary_key=True, default=new_id)
    session_id = Column(
        String(32), ForeignKey("video_sessions.id"), nullable=False
    )
    person_id = Column(
        String(32), ForeignKey("persons.id"), nullable=True
    )
    local_track_id = Column(Integer, nullable=False)
    first_seen_seconds = Column(Float, nullable=True)
    last_seen_seconds = Column(Float, nullable=True)
    match_status = Column(String(30), default="unmatched")
    match_similarity = Column(Float, nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "session_id",
            "local_track_id",
            name="uq_session_local_track",
        ),
    )

    session = relationship("VideoSession", back_populates="tracks")
    person = relationship("Person", back_populates="tracks")
    observations = relationship(
        "TrackObservation", back_populates="track"
    )


class TrackObservation(Base):
    __tablename__ = "track_observations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    track_id = Column(
        String(32), ForeignKey("tracks.id"), nullable=False
    )
    frame_number = Column(Integer, nullable=False)
    timestamp_seconds = Column(Float, nullable=False)
    confidence = Column(Float, nullable=False)
    bbox = Column(JSON, nullable=False)

    __table_args__ = (
        UniqueConstraint(
            "track_id",
            "frame_number",
            name="uq_track_frame",
        ),
    )

    track = relationship("Track", back_populates="observations")


class Incident(Base):
    __tablename__ = "incidents"

    id = Column(String(32), primary_key=True, default=new_id)
    session_id = Column(
        String(32), ForeignKey("video_sessions.id"), nullable=False
    )
    incident_type = Column(String(30), nullable=False)
    start_seconds = Column(Float, nullable=False)
    end_seconds = Column(Float, nullable=True)
    confidence = Column(Float, nullable=True)
    status = Column(String(30), default="unverified")
    detected_at = Column(DateTime(timezone=True), default=now_utc)

    session = relationship("VideoSession", back_populates="incidents")
    participants = relationship(
        "IncidentParticipant", back_populates="incident"
    )
    alerts = relationship("Alert", back_populates="incident")


class IncidentParticipant(Base):
    __tablename__ = "incident_participants"

    incident_id = Column(
        String(32), ForeignKey("incidents.id"), primary_key=True
    )
    track_id = Column(
        String(32), ForeignKey("tracks.id"), primary_key=True
    )
    association_status = Column(
        String(30), default="candidate"
    )

    incident = relationship("Incident", back_populates="participants")
    track = relationship("Track")


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(String(32), primary_key=True, default=new_id)
    incident_id = Column(
        String(32), ForeignKey("incidents.id"), nullable=False
    )
    message = Column(Text, nullable=False)
    severity = Column(String(20), default="medium")
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=now_utc)

    incident = relationship("Incident", back_populates="alerts")


class Recording(Base):
    __tablename__ = "recordings"

    id = Column(String(32), primary_key=True, default=new_id)
    session_id = Column(
        String(32), ForeignKey("video_sessions.id"), nullable=False
    )
    incident_id = Column(
        String(32), ForeignKey("incidents.id"), nullable=True
    )
    file_path = Column(Text, nullable=False)
    recording_type = Column(String(30), default="source")
    start_seconds = Column(Float, nullable=True)
    end_seconds = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), default=now_utc)
