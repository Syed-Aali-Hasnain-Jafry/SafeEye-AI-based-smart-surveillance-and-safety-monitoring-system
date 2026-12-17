import cv2
import numpy as np

from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import Response

from ..dip_lab import (
    grayscale,
    noise_reduction,
    custom_filter,
    contrast_enhancement,
    edge_detection
)

router = APIRouter(prefix="/dip", tags=["DIP"])


@router.post("/process")
async def process_image(
    operation: str,
    file: UploadFile = File(...)
):
    contents = await file.read(10 * 1024 * 1024 + 1)

    if len(contents) > 10 * 1024 * 1024:
        raise HTTPException(413, "Image is too large")

    image = cv2.imdecode(
        np.frombuffer(contents, np.uint8),
        cv2.IMREAD_COLOR
    )

    if image is None:
        raise HTTPException(400, "Invalid image")

    operations = {
        "grayscale": grayscale,
        "filter": noise_reduction,
        "custom": custom_filter,
        "clahe": contrast_enhancement,
        "edges": edge_detection
    }

    if operation not in operations:
        raise HTTPException(400, "Invalid operation")

    result = operations[operation](image)

    success, encoded = cv2.imencode(".png", result)

    if not success:
        raise HTTPException(500, "Image encoding failed")

    return Response(
        content=encoded.tobytes(),
        media_type="image/png"
    )
