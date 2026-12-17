import cv2
import sys
from pathlib import Path

sys.path.insert(0, "src")

from safeye.dip_lab import (
    grayscale,
    noise_reduction,
    custom_filter,
    contrast_enhancement,
    edge_detection
)

image = cv2.imread("bus.jpg")

if image is None:
    raise ValueError("Image not found")

Path("runs/dip_lab").mkdir(parents=True, exist_ok=True)

cv2.imwrite("runs/dip_lab/original.jpg", image)
cv2.imwrite("runs/dip_lab/grayscale.jpg", grayscale(image))
cv2.imwrite("runs/dip_lab/filtered.jpg", noise_reduction(image))
cv2.imwrite("runs/dip_lab/custom_filter.jpg", custom_filter(image))
cv2.imwrite("runs/dip_lab/clahe.jpg", contrast_enhancement(image))
cv2.imwrite("runs/dip_lab/edges.jpg", edge_detection(image))

print("All DIP operations completed successfully!")