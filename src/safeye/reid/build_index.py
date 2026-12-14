
from pathlib import Path
import json
import re

from src.safeye.reid.osnet_extractor import OSNetExtractor


def build_index(
    crop_dir="runs/person_crops/demo",
    output_file="data/person_embeddings.json",
):
    root = Path(__file__).resolve().parents[3]

    crop_dir = root / crop_dir
    output_file = root / output_file

    if not crop_dir.is_dir():
        raise FileNotFoundError(crop_dir)

    extractor = OSNetExtractor()
    records = []

    for image_path in sorted(crop_dir.glob("track_*.jpg")):
        match = re.match(
            r"track_(\d+)_frame_(\d+)\.jpg",
            image_path.name,
        )

        if match is None:
            continue

        track_id, frame_number = map(int, match.groups())

        embedding = extractor.extract(image_path)

        records.append({
            "video_id": "demo",
            "track_id": track_id,
            "frame_number": frame_number,
            "image_path": str(image_path.relative_to(root)),
            "embedding": embedding.tolist(),
        })

        print(f"Indexed track {track_id}")

    output_file.parent.mkdir(parents=True, exist_ok=True)

    with output_file.open("w", encoding="utf-8") as file:
        json.dump(records, file, indent=2)

    print("\nPerson embeddings saved:", len(records))
    print("Database file:", output_file)


if __name__ == "__main__":
    build_index()
