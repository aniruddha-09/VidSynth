"""Speech-to-text transcription using OpenAI Whisper."""

import subprocess
from pathlib import Path

from app.core.config import settings
from app.models.schemas import TranscriptResult, TranscriptSegment
from app.utils.logger import get_logger

logger = get_logger(__name__)

_model = None


def _load_model():
    """Lazy-load the Whisper model."""
    global _model
    if _model is None:
        import whisper

        logger.info("Loading Whisper model: %s", settings.whisper_model)
        _model = whisper.load_model(
            settings.whisper_model, device=settings.whisper_device
        )
        logger.info("Whisper model loaded")
    return _model


def extract_audio(video_path: Path, output_path: Path) -> Path:
    """Extract audio track from video using FFmpeg."""
    audio_path = output_path / "audio.wav"
    cmd = [
        "ffmpeg",
        "-i",
        str(video_path),
        "-vn",
        "-acodec",
        "pcm_s16le",
        "-ar",
        "16000",
        "-ac",
        "1",
        "-y",
        str(audio_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg audio extraction failed: {result.stderr[:500]}")
    logger.info("Audio extracted to %s", audio_path)
    return audio_path


def transcribe(audio_path: Path) -> TranscriptResult:
    """Transcribe audio file using Whisper.

    Returns structured transcript with per-segment timestamps.
    """
    model = _load_model()
    logger.info("Transcribing %s", audio_path)

    result = model.transcribe(
        str(audio_path),
        task="transcribe",
        verbose=False,
        word_timestamps=False,
    )

    segments = []
    for seg in result.get("segments", []):
        segments.append(
            TranscriptSegment(
                start=round(seg["start"], 2),
                end=round(seg["end"], 2),
                text=seg["text"].strip(),
            )
        )

    full_text = " ".join(s.text for s in segments)
    language = result.get("language", "en")

    logger.info(
        "Transcription complete: %d segments, %d words, language=%s",
        len(segments),
        len(full_text.split()),
        language,
    )

    return TranscriptResult(
        language=language,
        segments=segments,
        full_text=full_text,
    )
