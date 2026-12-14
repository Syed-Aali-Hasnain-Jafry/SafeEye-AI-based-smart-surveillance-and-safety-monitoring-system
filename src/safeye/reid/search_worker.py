
import argparse
import contextlib
import io
import json
import sys

from src.safeye.reid.search_person import search_person


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", required=True)
    parser.add_argument("--top-k", type=int, default=5)
    args = parser.parse_args()

    try:
        # Keep OSNet initialization logs out of JSON output.
        with contextlib.redirect_stdout(io.StringIO()):
            results = search_person(
                image_path=args.image,
                top_k=args.top_k,
            )

        print(json.dumps({
            "success": True,
            "matches": results,
        }))

    except Exception as exc:
        print(
            json.dumps({
                "success": False,
                "error": str(exc),
            }),
            file=sys.stderr,
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
