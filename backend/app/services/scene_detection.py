"""Video scene detection and keyframe extraction."""

import cv2
from pathlib import Path

from scenedetect import open_video, SceneManager, ContentDetector

from app.core.config import settings
from app.models.schemas import SceneInfo
from app.utils.logger import get_logger

logger = get_logger(__name__)


def detect_scenes(video_path: Path) -> list[tuple[float, float]]:
    """Detect scene boundaries using PySceneDetect ContentDetector.

    Returns list of (start_seconds, end_seconds) tuples.
    """
    video = open_video(str(video_path))
    scene_manager = SceneManager()
    scene_manager.add_detector(
        ContentDetector(
            threshold=settings.scene_threshold,
            min_scene_len=int(
                settings.min_scene_length_seconds * video.frame_rate
            ),
        )
    )

    scene_manager.detect_scenes(video, show_progress=False)
    scene_list = scene_manager.get_scene_list()

    boundaries = []
    for start, end in scene_list:
        boundaries.append(
            (start.get_seconds(), end.get_seconds())
        )

    logger.info("Detected %d scenes in %s", len(boundaries), video_path.name)
    return boundaries


def extract_keyframes(
    video_path: Path,
    scenes: list[tuple[float, float]],
    output_dir: Path,
) -> list[SceneInfo]:
    """Extract a representative keyframe from each scene.

    Picks the frame at the midpoint of each scene.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    results: list[SceneInfo] = []

    for idx, (start, end) in enumerate(scenes, 1):
        mid_time = (start + end) / 2
        mid_frame = int(mid_time * fps)

        cap.set(cv2.CAP_PROP_POS_FRAMES, mid_frame)
        ret, frame = cap.read()

        keyframe_path: str | None = None
        if ret:
            filename = f"scene_{idx:03d}.jpg"
            filepath = output_dir / filename
            cv2.imwrite(
                str(filepath),
                frame,
                [cv2.IMWRITE_JPEG_QUALITY, settings.keyframe_quality],
            )
            keyframe_path = str(filepath)

        results.append(
            SceneInfo(
                scene_number=idx,
                start_time=round(start, 2),
                end_time=round(end, 2),
                duration=round(end - start, 2),
                keyframe_path=keyframe_path,
            )
        )

    cap.release()
    logger.info("Extracted %d keyframes to %s", len(results), output_dir)
    return results
