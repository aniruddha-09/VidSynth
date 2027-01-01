"""Export results in various formats."""

import json
from datetime import timedelta

from app.models.schemas import VideoResult
from app.utils.logger import get_logger

logger = get_logger(__name__)


def _format_timestamp(seconds: float) -> str:
    """Convert seconds to HH:MM:SS,mmm format."""
    td = timedelta(seconds=seconds)
    total_seconds = int(td.total_seconds())
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    secs = total_seconds % 60
    millis = int((seconds - int(seconds)) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def export_markdown(result: VideoResult, filename: str) -> str:
    """Export analysis result as Markdown."""
    lines = [
        f"# {result.summary.title}",
        "",
        f"**Duration:** {timedelta(seconds=int(result.duration_seconds))}  ",
        f"**Words:** {result.word_count:,}  ",
        f"**Scenes:** {len(result.scenes)}  ",
        f"**Chapters:** {len(result.chapters)}  ",
        "",
        "---",
        "",
        "## Summary",
        "",
        result.summary.summary,
        "",
    ]

    if result.summary.key_takeaways:
        lines.append("## Key Takeaways")
        lines.append("")
        for point in result.summary.key_takeaways:
            lines.append(f"- {point}")
        lines.append("")

    if result.summary.topics:
        lines.append("## Topics")
        lines.append("")
        lines.append(", ".join(result.summary.topics))
        lines.append("")

    if result.chapters:
        lines.append("## Chapters")
        lines.append("")
        for ch in result.chapters:
            ts = _format_timestamp(ch.start_time).split(",")[0]
            lines.append(f"### [{ts}] {ch.title}")
            lines.append("")
            lines.append(ch.summary)
            lines.append("")

    lines.append("## Full Transcript")
    lines.append("")
    for seg in result.transcript.segments:
        ts = _format_timestamp(seg.start).split(",")[0]
        lines.append(f"**[{ts}]** {seg.text}")
    lines.append("")

    return "\n".join(lines)


def export_srt(result: VideoResult) -> str:
    """Export transcript as SRT subtitle file."""
    lines = []
    for idx, seg in enumerate(result.transcript.segments, 1):
        start = _format_timestamp(seg.start)
        end = _format_timestamp(seg.end)
        lines.append(str(idx))
        lines.append(f"{start} --> {end}")
        lines.append(seg.text)
        lines.append("")

    return "\n".join(lines)


def export_json(result: VideoResult) -> str:
    """Export full result as formatted JSON."""
    return result.model_dump_json(indent=2)
