
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from tinydb import TinyDB, Query


ROOT = Path(__file__).resolve().parents[3]
DATABASE_PATH = ROOT / "data" / "safeye_surveillance.json"


def utc_now():
    return datetime.now(timezone.utc).isoformat()


class SurveillanceStore:
    """
    Persistent surveillance records for SafEye.

    Uses the same TinyDB file as TrackingStore.
    Keep database writes coordinated in one backend process.
    """

    def __init__(self, database_path=DATABASE_PATH):
        path = Path(database_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        self.db = TinyDB(path)
        self.sessions = self.db.table("sessions")
        self.persons = self.db.table("persons")
        self.track_links = self.db.table("track_links")
        self.incidents = self.db.table("incidents")
        self.alerts = self.db.table("alerts")

    def create_session(
        self,
        video_id,
        camera_id,
        filename,
        location="Unspecified",
    ):
        Session = Query()

        existing = self.sessions.get(
            Session.video_id == str(video_id)
        )
        if existing:
            return dict(existing)

        record = {
            "video_id": str(video_id),
            "camera_id": str(camera_id),
            "filename": str(filename),
            "location": str(location),
            "status": "uploaded",
            "created_at": utc_now(),
            "frames_processed": 0,
            "duration_seconds": 0.0,
        }

        self.sessions.insert(record)
        return record

    def update_session(
        self,
        video_id,
        status,
        frames_processed=0,
        duration_seconds=0.0,
    ):
        Session = Query()

        if not self.sessions.contains(
            Session.video_id == str(video_id)
        ):
            raise ValueError("Session not found")

        self.sessions.update(
            {
                "status": str(status),
                "frames_processed": int(frames_processed),
                "duration_seconds": float(duration_seconds),
                "updated_at": utc_now(),
            },
            Session.video_id == str(video_id),
        )

    def create_person(self):
        """
        Allocate a persistent SafEye person ID.

        This creates a registry entry, not a verified
        real-world identity.
        """
        person_id = f"P-{uuid4().hex[:12].upper()}"

        record = {
            "person_id": person_id,
            "created_at": utc_now(),
            "status": "provisional",
        }

        self.persons.insert(record)
        return record

    def link_track(
        self,
        video_id,
        camera_id,
        track_id,
        person_id=None,
        match_status="new",
        similarity=None,
    ):
        """
        Link a local ByteTrack trajectory to a
        persistent SafEye person record.
        """
        Link = Query()
        Person = Query()

        existing = self.track_links.get(
            (Link.video_id == str(video_id))
            & (Link.camera_id == str(camera_id))
            & (Link.track_id == int(track_id))
        )

        if existing:
            return dict(existing)

        if person_id is None:
            person_id = self.create_person()["person_id"]
            match_status = "new"

        elif not self.persons.contains(
            Person.person_id == str(person_id)
        ):
            raise ValueError("Person ID does not exist")

        record = {
            "video_id": str(video_id),
            "camera_id": str(camera_id),
            "track_id": int(track_id),
            "person_id": str(person_id),
            "match_status": str(match_status),
            "similarity": similarity,
            "first_seen_at": utc_now(),
        }

        self.track_links.insert(record)
        return record

    def get_track_person(
        self,
        video_id,
        camera_id,
        track_id,
    ):
        Link = Query()

        result = self.track_links.get(
            (Link.video_id == str(video_id))
            & (Link.camera_id == str(camera_id))
            & (Link.track_id == int(track_id))
        )

        return dict(result) if result else None

    def create_incident(
        self,
        video_id,
        camera_id,
        incident_type,
        timestamp_seconds,
        participant_ids,
        confidence=None,
        location="Unspecified",
        evidence_path=None,
    ):
        """
        Save a candidate incident and generate an alert.

        Incident detection must be performed separately
        by a model; this method only stores its result.
        """
        if incident_type not in {"fighting", "smoking"}:
            raise ValueError("Unsupported incident type")

        

        Person = Query()

        for person_id in participant_ids:
            if not self.persons.contains(
                Person.person_id == str(person_id)
            ):
                raise ValueError(
                    f"Unknown person ID: {person_id}"
                )

        incident_id = uuid4().hex

        record = {
            "incident_id": incident_id,
            "video_id": str(video_id),
            "camera_id": str(camera_id),
            "incident_type": incident_type,
            "participant_ids": list(dict.fromkeys(participant_ids)),
            "timestamp_seconds": round(
                float(timestamp_seconds), 3
            ),
            "detected_at": utc_now(),
            "location": str(location),
            "confidence": confidence,
            "status": "unverified",
            "evidence_path": evidence_path,
        }

        self.incidents.insert(record)

        alert = {
            "alert_id": uuid4().hex,
            "incident_id": incident_id,
            "message": (
                f"Possible {incident_type} detected "
                f"at {location}, video time "
                f"{timestamp_seconds:.1f}s. "
                f"Participants: {', '.join(participant_ids)}"
            ),
            "severity": (
                "high" if incident_type == "fighting"
                else "medium"
            ),
            "created_at": utc_now(),
            "read": False,
        }

        self.alerts.insert(alert)

        return {
            "incident": record,
            "alert": alert,
        }

    def list_sessions(self):
        return sorted(
            (dict(x) for x in self.sessions.all()),
            key=lambda x: x["created_at"],
            reverse=True,
        )

    def list_incidents(self, video_id=None):
        Incident = Query()

        records = (
            self.incidents.all()
            if video_id is None
            else self.incidents.search(
                Incident.video_id == str(video_id)
            )
        )

        return sorted(
            (dict(x) for x in records),
            key=lambda x: x["detected_at"],
            reverse=True,
        )

    def list_alerts(self, unread_only=False):
        Alert = Query()

        records = (
            self.alerts.search(Alert.read == False)
            if unread_only
            else self.alerts.all()
        )

        return sorted(
            (dict(x) for x in records),
            key=lambda x: x["created_at"],
            reverse=True,
        )

    def person_history(self, person_id):
        Link = Query()
        Incident = Query()

        return {
            "person_id": person_id,
            "tracks": [
                dict(x) for x in self.track_links.search(
                    Link.person_id == str(person_id)
                )
            ],
            "incidents": [
                dict(x) for x in self.incidents.search(
                    Incident.participant_ids.any(
                        [str(person_id)]
                    )
                )
            ],
        }

    def dashboard_summary(self):
        unread = sum(
            not alert.get("read", False)
            for alert in self.alerts.all()
        )

        return {
            "total_sessions": len(self.sessions),
            "registered_persons": len(self.persons),
            "total_incidents": len(self.incidents),
            "unread_alerts": unread,
        }

    def close(self):
        self.db.close()

