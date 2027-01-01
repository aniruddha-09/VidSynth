"""Auto-select the best thumbnail from extracted keyframes."""

from pathlib import Path

import cv2
import numpy as np

from app.utils.logger import get_logger

logger = get_logger(__name__)


def compute_image_quality(image: np.ndarray) -> float:
    """Score an image based on sharpness, brightness, and contrast.

    Higher score = better thumbnail candidate.
    """
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    # Sharpness: Laplacian variance (higher = sharper)
    laplacian = cv2.Laplacian(gray, cv2.CV_64F)
    sharpness = laplacian.var()

    # Brightness: mean pixel value (ideal ~120-140)
    mean_brightness = gray.mean()
    brightness_score = 1.0 - abs(mean_brightness - 130) / 130.0

    # Contrast: standard deviation of pixel values
    contrast = gray.std()
    contrast_score = min(contrast / 80.0, 1.0)

    # Color variance (colorful images are more interesting)
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    saturation = hsv[:, :, 1].mean() / 255.0

    # Weighted combination
    score = (
        0.35 * min(sharpness / 500.0, 1.0)
        + 0.25 * max(brightness_score, 0.0)
        + 0.20 * contrast_score
        + 0.20 * saturation
    )

    return round(score, 4)


def select_best_thumbnail(keyframes_dir: Path, output_path: Path) -> str | None:
    """Select the highest-quality keyframe as the video thumbnail.

    Returns the path to the saved thumbnail, or None if no keyframes exist.
    """
    keyframe_files = sorted(keyframes_dir.glob("scene_*.jpg"))
    if not keyframe_files:
        return None

    best_score = -1.0
    best_path: Path | None = None

    for kf_path in keyframe_files:
        image = cv2.imread(str(kf_path))
        if image is None:
            continue

        score = compute_image_quality(image)
        if score > best_score:
            best_score = score
            best_path = kf_path

    if best_path is None:
        return None

    # Save as thumbnail
    thumb_path = output_path / "thumbnail.jpg"
    image = cv2.imread(str(best_path))

    # Resize to standard thumbnail size (640x360)
    h, w = image.shape[:2]
    target_w, target_h = 640, 360
    scale = max(target_w / w, target_h / h)
    resized = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)

    # Center crop
    rh, rw = resized.shape[:2]
    start_x = (rw - target_w) // 2
    start_y = (rh - target_h) // 2
    cropped = resized[start_y : start_y + target_h, start_x : start_x + target_w]

    cv2.imwrite(str(thumb_path), cropped, [cv2.IMWRITE_JPEG_QUALITY, 90])

    logger.info("Best thumbnail: %s (score=%.4f)", best_path.name, best_score)
    return str(thumb_path)
