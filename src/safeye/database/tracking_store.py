from pathlib import Path

from tinydb import Query, TinyDB


# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parents[3]

# Local NoSQL database
DATABASE_PATH = PROJECT_ROOT / "data" / "safeye_tracking.json"


class TrackingStore:
    def __init__(self, database_path=DATABASE_PATH):
        self.database_path = Path(database_path)

        # Create the database directory if needed
        self.database_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        # Open the TinyDB database
        self.db = TinyDB(self.database_path)
        self.tracks = self.db.table("tracks")

    def save_frame(
        self,
        video_id,
        camera_id,
        frame_number,
        timestamp_seconds,
        detections,
    ):
        """
        Save all tracked people detected in one video frame.
        """

        Track = Query()

        for person in detections:
            track_id = int(person["track_id"])

            record = {
                "video_id": str(video_id),
                "camera_id": str(camera_id),
                "frame_number": int(frame_number),
                "timestamp_seconds": round(
                    float(timestamp_seconds), 3
                ),
                "track_id": track_id,
                "confidence": float(person["confidence"]),
                "bbox": [
                    float(value)
                    for value in person["bbox"]
                ],
            }

            # Update an existing record if the same
            # video, frame and track are processed again.
            self.tracks.upsert(
                record,
                (Track.video_id == str(video_id))
                & (Track.frame_number == int(frame_number))
                & (Track.track_id == track_id),
            )

    def get_video_tracks(self, video_id):
        """
        Retrieve tracking records for a particular video.
        """

        Track = Query()

        records = self.tracks.search(
            Track.video_id == str(video_id)
        )

        return sorted(
            records,
            key=lambda item: (
                item["frame_number"],
                item["track_id"],
            ),
        )

    def get_unique_track_ids(self, video_id):
        """
        Return the distinct tracking IDs within a video.
        """

        records = self.get_video_tracks(video_id)

        return sorted({
            record["track_id"]
            for record in records
        })

    def close(self):
        """
        Close the database connection.
        """

        self.db.close()