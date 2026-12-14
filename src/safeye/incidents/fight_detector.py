
from pathlib import Path

import cv2
from ultralytics import YOLO


ROOT = Path(__file__).resolve().parents[3]

MODEL_PATH = (
    ROOT
    / "external"
    / "fight-detection-surveillance"
    / "models"
    / "fight_yolov8m_cls.pt"
)


class FightDetector:
    """Detect candidate fighting intervals in surveillance video."""

    def __init__(self, threshold=0.70, sample_every=5):
        if not MODEL_PATH.is_file():
            raise FileNotFoundError(MODEL_PATH)

        self.model = YOLO(str(MODEL_PATH))
        self.threshold = threshold
        self.sample_every = sample_every

        self.fight_index = next(
            index
            for index, name in self.model.names.items()
            if name.lower() == "fight"
        )

    def analyze(self, video_path, max_seconds=30):
        cap = cv2.VideoCapture(str(video_path))

        if not cap.isOpened():
            raise RuntimeError("Cannot open surveillance video.")

        fps = cap.get(cv2.CAP_PROP_FPS)

        if fps <= 0 or fps > 120:
            fps = 25.0

        frame_number = 0
        samples = []

        try:
            while cap.isOpened():
                if frame_number / fps >= max_seconds:
                    break

                success, frame = cap.read()

                if not success:
                    break

                if frame_number % self.sample_every == 0:
                    result = self.model.predict(
                        frame,
                        imgsz=224,
                        device="cpu",
                        verbose=False,
                    )[0]

                    probability = float(
                        result.probs.data[
                            self.fight_index
                        ].item()
                    )

                    samples.append({
                        "time": round(frame_number / fps, 3),
                        "fight_score": probability,
                    })

                frame_number += 1

        finally:
            cap.release()

        # Require three consecutive high-scoring samples.
        # This is an initial heuristic, not a validated threshold.
        events = []
        active = []

        def finish_event():
            if len(active) < 3:
                return

            events.append({
                "incident_type": "fighting",
                "start_seconds": active[0]["time"],
                "end_seconds": active[-1]["time"],
                "confidence": round(
                    sum(x["fight_score"] for x in active)
                    / len(active),
                    4,
                ),
                "samples": len(active),
            })

        for sample in samples:
            if sample["fight_score"] >= self.threshold:
                active.append(sample)
            else:
                finish_event()
                active = []

        finish_event()

        return {
            "frames_read": frame_number,
            "samples_analyzed": len(samples),
            "events": events,
        }
