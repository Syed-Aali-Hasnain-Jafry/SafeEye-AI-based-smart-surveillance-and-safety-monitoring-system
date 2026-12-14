
from pathlib import Path

from ultralytics import YOLO


ROOT = Path(__file__).resolve().parents[1]

MODEL_PATH = (
    ROOT
    / "external"
    / "fight-detection-surveillance"
    / "models"
    / "fight_yolov8m_cls.pt"
)


def main():
    if not MODEL_PATH.is_file():
        raise FileNotFoundError(
            f"Fight model not found: {MODEL_PATH}"
        )

    model = YOLO(str(MODEL_PATH))

    print("=" * 45)
    print("SAFEYE - FIGHT CLASSIFIER")
    print("=" * 45)

    print("MODEL LOADED")
    print("Task:", model.task)
    print("Classes:", model.names)

    if model.task != "classify":
        raise RuntimeError(
            "Expected a classification model."
        )


if __name__ == "__main__":
    main()
