
import argparse
import json
from pathlib import Path

import cv2

from src.safeye.reid.osnet_extractor import OSNetExtractor


ROOT = Path(__file__).resolve().parents[3]
TRACK_DB = ROOT / "data" / "safeye_tracking.json"
INDEX_PATH = ROOT / "data" / "person_embeddings.json"
UPLOAD_DIR = ROOT / "datasets" / "uploads"
CROP_DIR = ROOT / "runs" / "person_crops"


def index_video(video_id):
    # Locate the actual uploaded video.
    videos = [
        path
        for ext in (".mp4", ".avi")
        if (path := UPLOAD_DIR / f"{video_id}{ext}").is_file()
    ]

    if not videos:
        raise FileNotFoundError(
            f"Uploaded video not found: {video_id}"
        )

    if not TRACK_DB.is_file():
        raise FileNotFoundError(TRACK_DB)

    # Read the existing TinyDB tracking observations.
    with TRACK_DB.open("r", encoding="utf-8") as file:
        database = json.load(file)

    tracks = database.get("tracks", {})
    records = [
        row for row in tracks.values()
        if row.get("video_id") == video_id
    ]

    if not records:
        raise ValueError(
            "No tracking observations for this video."
        )

    # Choose one good detection per local track.
    # Prefer high-confidence, larger person crops.
    best = {}

    for row in records:
        tid = int(row["track_id"])
        x1, y1, x2, y2 = row["bbox"]

        area = max(0, x2 - x1) * max(0, y2 - y1)
        score = float(row["confidence"]) * (area ** 0.5)

        if tid not in best or score > best[tid][0]:
            best[tid] = (score, row)

    capture = cv2.VideoCapture(str(videos[0]))

    if not capture.isOpened():
        raise RuntimeError("Cannot open uploaded video.")

    extractor = OSNetExtractor()
    output_dir = CROP_DIR / video_id
    output_dir.mkdir(parents=True, exist_ok=True)

    new_records = []

    try:
        for track_id, (_, row) in sorted(best.items()):
            frame_index = int(row["frame_number"]) - 1

            capture.set(
                cv2.CAP_PROP_POS_FRAMES,
                frame_index,
            )

            success, frame = capture.read()

            if not success:
                continue

            height, width = frame.shape[:2]

            x1, y1, x2, y2 = map(int, row["bbox"])

            x1 = max(0, min(x1, width))
            x2 = max(0, min(x2, width))
            y1 = max(0, min(y1, height))
            y2 = max(0, min(y2, height))

            if x2 <= x1 or y2 <= y1:
                continue

            crop = frame[y1:y2, x1:x2]

            if crop.size == 0:
                continue

            image_path = output_dir / f"track_{track_id}.jpg"

            if not cv2.imwrite(str(image_path), crop):
                continue

            embedding = extractor.extract(image_path)

            new_records.append({
                "video_id": video_id,
                "track_id": track_id,
                "frame_number": int(row["frame_number"]),
                "timestamp_seconds": row["timestamp_seconds"],
                "image_path": str(
                    image_path.relative_to(ROOT)
                ),
                "embedding": embedding.tolist(),
            })

            print(
                f"Indexed video {video_id[:8]} "
                f"track {track_id}"
            )

    finally:
        capture.release()

    # Preserve other video indexes but replace any
    # previously indexed records for this video.
    existing = []

    if INDEX_PATH.is_file():
        with INDEX_PATH.open("r", encoding="utf-8") as file:
            existing = json.load(file)

    existing = [
        row for row in existing
        if row.get("video_id") != video_id
    ]

    combined = existing + new_records

    INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)

    with INDEX_PATH.open("w", encoding="utf-8") as file:
        json.dump(combined, file)

    print("\nVIDEO INDEXING COMPLETE")
    print("Video ID:", video_id)
    print("Tracks indexed:", len(new_records))
    print("Total indexed records:", len(combined))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--video-id", required=True)
    args = parser.parse_args()

    index_video(args.video_id)
