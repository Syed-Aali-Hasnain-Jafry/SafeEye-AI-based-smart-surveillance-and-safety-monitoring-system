
import argparse
from pathlib import Path

import cv2
import numpy as np
from ultralytics import YOLO


ROOT = Path(__file__).resolve().parents[1]

MODEL_PATH = (
    ROOT
    / "external"
    / "fight-detection-surveillance"
    / "models"
    / "fight_yolov8m_cls.pt"
)


def analyze_video(video_path, sample_every=5):
    model = YOLO(str(MODEL_PATH))

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        raise RuntimeError(f"Cannot open: {video_path}")

    fight_scores = []
    sampled = 0
    frame_number = 0

    try:
        while True:
            success, frame = cap.read()

            if not success:
                break

            if frame_number % sample_every == 0:
                result = model.predict(
                    frame,
                    imgsz=224,
                    verbose=False,
                    device="cpu",
                )[0]

                names = model.names

                fight_idx = next(
                    idx for idx, name in names.items()
                    if name.lower() == "fight"
                )

                probability = float(
                    result.probs.data[fight_idx].item()
                )

                fight_scores.append(probability)
                sampled += 1

            frame_number += 1

    finally:
        cap.release()

    if not fight_scores:
        raise RuntimeError("No frames analyzed.")

    mean_score = float(np.mean(fight_scores))
    peak_score = float(np.max(fight_scores))

    print("\nSAFEYE FIGHT DETECTION TEST")
    print("=" * 45)
    print("Video:", video_path.name)
    print("Frames analyzed:", sampled)
    print("Average Fight score:", round(mean_score, 4))
    print("Maximum Fight score:", round(peak_score, 4))

    # Preliminary evaluation only.
    # This is NOT a validated alert threshold.
    prediction = (
        "Fight candidate"
        if mean_score >= 0.5
        else "NonFight candidate"
    )

    print("Preliminary classification:", prediction)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--video", required=True)
    args = parser.parse_args()

    analyze_video(Path(args.video).resolve())
