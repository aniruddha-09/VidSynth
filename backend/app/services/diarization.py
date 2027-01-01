"""Speaker diarization — identify who is speaking and when."""

from pathlib import Path

from app.core.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

_pipeline = None


def _load_pipeline():
    """Lazy-load the speaker diarization pipeline."""
    global _pipeline
    if _pipeline is None:
        try:
            from pyannote.audio import Pipeline as PyannotePipeline

            logger.info("Loading speaker diarization pipeline")
            _pipeline = PyannotePipeline.from_pretrained(
                "pyannote/speaker-diarization-3.1",
                use_auth_token=False,
            )
            logger.info("Diarization pipeline loaded")
        except Exception as e:
            logger.warning("Diarization unavailable: %s", e)
            _pipeline = "unavailable"
    return _pipeline


def diarize(audio_path: Path) -> list[dict]:
    """Run speaker diarization on an audio file.

    Returns list of segments: [
        {"start": 0.0, "end": 5.2, "speaker": "SPEAKER_00"},
        ...
    ]
    """
    if not settings.diarization_enabled:
        logger.info("Diarization disabled via config")
        return []

    pipe = _load_pipeline()
    if pipe == "unavailable" or pipe is None:
        logger.info("Diarization pipeline not available, using fallback")
        return _fallback_diarization(audio_path)

    try:
        diarization = pipe(str(audio_path))

        segments = []
        for turn, _, speaker in diarization.itertracks(yield_label=True):
            segments.append(
                {
                    "start": round(turn.start, 2),
                    "end": round(turn.end, 2),
                    "speaker": speaker,
                }
            )

        # Merge consecutive segments from the same speaker
        merged = _merge_consecutive(segments)
        logger.info("Diarization complete: %d segments, %d speakers",
                     len(merged), len(set(s["speaker"] for s in merged)))
        return merged

    except Exception as e:
        logger.warning("Diarization failed, using fallback: %s", e)
        return _fallback_diarization(audio_path)


def _merge_consecutive(segments: list[dict], gap: float = 0.5) -> list[dict]:
    """Merge consecutive segments from the same speaker within a time gap."""
    if not segments:
        return []

    merged = [segments[0].copy()]
    for seg in segments[1:]:
        last = merged[-1]
        if seg["speaker"] == last["speaker"] and seg["start"] - last["end"] < gap:
            last["end"] = seg["end"]
        else:
            merged.append(seg.copy())
    return merged


def _fallback_diarization(audio_path: Path) -> list[dict]:
    """Simple energy-based fallback when pyannote is unavailable.

    Groups the audio into speaker turns by detecting silence gaps.
    Uses a single-speaker assumption with silence-based splitting.
    """
    try:
        import subprocess
        import json as json_mod

        # Use FFmpeg to detect silence boundaries
        result = subprocess.run(
            [
                "ffmpeg", "-i", str(audio_path),
                "-af", "silencedetect=noise=-30dB:d=1.5",
                "-f", "null", "-",
            ],
            capture_output=True, text=True, timeout=120,
        )

        # Parse silence boundaries from stderr
        silence_starts = []
        silence_ends = []
        for line in result.stderr.split("\n"):
            if "silence_start" in line:
                try:
                    val = float(line.split("silence_start:")[1].strip().split()[0])
                    silence_starts.append(val)
                except (ValueError, IndexError):
                    pass
            elif "silence_end" in line:
                try:
                    val = float(line.split("silence_end:")[1].strip().split()[0])
                    silence_ends.append(val)
                except (ValueError, IndexError):
                    pass

        if not silence_starts:
            return [{"start": 0.0, "end": 9999.0, "speaker": "SPEAKER_00"}]

        # Create speaking segments between silence regions
        segments = []
        speaker_idx = 0
        prev_end = 0.0

        for i, s_start in enumerate(silence_starts):
            if s_start > prev_end + 0.5:
                segments.append({
                    "start": round(prev_end, 2),
                    "end": round(s_start, 2),
                    "speaker": f"SPEAKER_{speaker_idx:02d}",
                })
            if i < len(silence_ends):
                prev_end = silence_ends[i]
                # Alternate speakers at long pauses
                if i < len(silence_starts) - 1:
                    gap = silence_ends[i] - silence_starts[i]
                    if gap > 3.0:
                        speaker_idx = (speaker_idx + 1) % 4

        return segments if segments else [
            {"start": 0.0, "end": 9999.0, "speaker": "SPEAKER_00"}
        ]

    except Exception as e:
        logger.debug("Fallback diarization failed: %s", e)
        return [{"start": 0.0, "end": 9999.0, "speaker": "SPEAKER_00"}]
