import cv2
import numpy as np


def grayscale(frame):
    return cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)


def noise_reduction(frame):
    return cv2.GaussianBlur(frame, (5, 5), 0)


def custom_filter(frame):
    kernel = np.array([
        [1, 2, 1],
        [2, 4, 2],
        [1, 2, 1]
    ], dtype=np.float32) / 16

    return cv2.filter2D(frame, -1, kernel)


def contrast_enhancement(frame):
    gray = grayscale(frame)

    clahe = cv2.createCLAHE(
        clipLimit=2.0,
        tileGridSize=(8, 8)
    )

    return clahe.apply(gray)


def edge_detection(frame):
    gray = grayscale(frame)
    return cv2.Canny(gray, 50, 150)