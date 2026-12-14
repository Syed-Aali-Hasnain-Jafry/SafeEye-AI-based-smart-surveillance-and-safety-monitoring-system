
import argparse
import json
from pathlib import Path

import numpy as np

from src.safeye.reid.osnet_extractor import OSNetExtractor


ROOT = Path(__file__).resolve().parents[3]
INDEX_PATH = ROOT / "data" / "person_embeddings.json"


def search_person(image_path, top_k=5):
    image_path = Path(image_path).resolve()

    if not image_path.is_file():
        raise FileNotFoundError(
            f"Reference image not found: {image_path}"
        )

    if not INDEX_PATH.is_file():
        raise FileNotFoundError(
            "Person index not found. Run build_index first."
        )

    with INDEX_PATH.open("r", encoding="utf-8") as file:
        records = json.load(file)

    if not records:
        raise ValueError("Person index is empty.")

    print("Loading OSNet model...")
    extractor = OSNetExtractor()

    print("Extracting reference image features...")
    query_embedding = extractor.extract(image_path)

    results = []

    for record in records:
        candidate_embedding = np.asarray(
            record["embedding"],
            dtype=np.float32,
        )

        similarity = extractor.similarity(
            query_embedding,
            candidate_embedding,
        )

        results.append({
            "video_id": record["video_id"],
            "track_id": record["track_id"],
            "frame_number": record["frame_number"],
            "image_path": record["image_path"],
            "similarity": round(similarity, 4),
        })

    results.sort(
        key=lambda item: item["similarity"],
        reverse=True,
    )

    return results[:top_k]


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--image",
        required=True,
        help="Path to the reference person photograph",
    )

    parser.add_argument(
        "--top-k",
        type=int,
        default=5,
    )

    args = parser.parse_args()

    results = search_person(
        image_path=args.image,
        top_k=args.top_k,
    )

    print("\nSAFEYE - PHOTO PERSON SEARCH")
    print("=" * 45)

    for rank, result in enumerate(results, start=1):
        print(
            f"{rank}. Track ID: {result['track_id']} | "
            f"Similarity: {result['similarity']:.4f}"
        )

        print("   Image:", result["image_path"])
        print("   Video:", result["video_id"])


if __name__ == "__main__":
    main()


