
import json
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np

from fastapi import APIRouter, File, HTTPException, UploadFile


router = APIRouter(prefix="/persons", tags=["Person Search"])

ROOT = Path(__file__).resolve().parents[3]

REID_PYTHON = (
    ROOT / ".venv-reid" / "Scripts" / "python.exe"
)

MAX_UPLOAD_SIZE = 8 * 1024 * 1024


@router.post("/search/photo")
def search_person_by_photo(
    file: UploadFile = File(...)
):
    """Find visually similar tracked people."""

    if not REID_PYTHON.is_file():
        raise HTTPException(
            status_code=503,
            detail="ReID Python environment not found.",
        )

    if file.content_type not in {
        "image/jpeg",
        "image/png",
    }:
        raise HTTPException(
            status_code=400,
            detail="Upload a JPEG or PNG image.",
        )

    image_bytes = file.file.read(MAX_UPLOAD_SIZE + 1)

    if len(image_bytes) > MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Image exceeds 8 MB.",
        )

    image_array = np.frombuffer(
        image_bytes, dtype=np.uint8
    )
    decoded = cv2.imdecode(
        image_array, cv2.IMREAD_COLOR
    )

    if decoded is None:
        raise HTTPException(
            status_code=400,
            detail="Invalid image.",
        )

    with tempfile.TemporaryDirectory() as folder:
        image_path = Path(folder) / "reference.jpg"

        if not cv2.imwrite(
            str(image_path), decoded
        ):
            raise HTTPException(
                status_code=500,
                detail="Could not prepare image.",
            )

        command = [
            str(REID_PYTHON),
            "-m",
            "src.safeye.reid.search_worker",
            "--image",
            str(image_path),
            "--top-k",
            "5",
        ]

        try:
            result = subprocess.run(
                command,
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
            )
        except subprocess.TimeoutExpired:
            raise HTTPException(
                status_code=504,
                detail="Person search timed out.",
            )

    if result.returncode != 0:
        raise HTTPException(
            status_code=500,
            detail="Person-search worker failed. Check backend logs.",
        )

    try:
        response = json.loads(result.stdout)
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=500,
            detail="Invalid worker response.",
        )

    if not response.get("success"):
        raise HTTPException(
            status_code=500,
            detail="Person search was unsuccessful.",
        )

    return response
