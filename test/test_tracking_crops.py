
import argparse
from pathlib import Path

import cv2

from src.safeye.tracking.person_tracker import PersonTracker


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--video", required=True)
    parser.add_argument("--max-frames", type=int, default=60)
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    video_path = Path(args.video).resolve()
    output_dir = root / "runs" / "person_crops" / "demo"
    output_dir.mkdir(parents=True, exist_ok=True)

    if not video_path.is_file():
        raise FileNotFoundError(video_path)

    tracker = PersonTracker(
        model_path=root / "yolo26n.pt",
        camera_id="demo_camera",
    )

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        raise RuntimeError("Cannot open input video.")

    saved_ids = set()
    frame_count = 0

    try:
        while frame_count < args.max_frames:
            success, frame = cap.read()

            if not success:
                break

            frame_count += 1
            result = tracker.process_frame(frame)

            height, width = frame.shape[:2]

            for track in result["tracks"]:
                track_id = track["track_id"]

                # Save one initial crop for each track.
                if track_id in saved_ids:
                    continue

                x1, y1, x2, y2 = map(
                    int, track["bbox"]
                )

                x1 = max(0, min(x1, width))
                x2 = max(0, min(x2, width))
                y1 = max(0, min(y1, height))
                y2 = max(0, min(y2, height))

                if x2 <= x1 or y2 <= y1:
                    continue

                crop = frame[y1:y2, x1:x2]

                if crop.size == 0:
                    continue

                filename = (
                    f"track_{track_id}_frame_{frame_count}.jpg"
                )
                destination = output_dir / filename

                if cv2.imwrite(str(destination), crop):
                    saved_ids.add(track_id)
                    print("Saved:", filename)

    finally:
        cap.release()

    print("\nFrames processed:", frame_count)
    print("Person crops saved:", len(saved_ids))
    print("Output directory:", output_dir)


if __name__ == "__main__":
    main()
