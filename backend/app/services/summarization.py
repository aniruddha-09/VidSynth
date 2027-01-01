"""AI-powered text summarization and chapter generation."""

import re
from textwrap import wrap as textwrap_wrap

from app.core.config import settings
from app.models.schemas import (
    Chapter,
    KeyMoment,
    SceneInfo,
    SummaryResult,
    TranscriptResult,
)
from app.utils.logger import get_logger

logger = get_logger(__name__)

_summarizer = None


def _load_summarizer():
    """Lazy-load the summarization pipeline."""
    global _summarizer
    if _summarizer is None:
        from transformers import pipeline

        logger.info("Loading summarizer: %s", settings.summarizer_model)
        _summarizer = pipeline(
            "summarization",
            model=settings.summarizer_model,
            device=-1,  # CPU
        )
        logger.info("Summarizer loaded")
    return _summarizer


def _chunk_text(text: str, max_tokens: int = 1024) -> list[str]:
    """Split text into chunks that fit within model input limits.

    Splits on sentence boundaries to preserve meaning.
    """
    sentences = re.split(r"(?<=[.!?])\s+", text)
    chunks: list[str] = []
    current: list[str] = []
    current_len = 0

    for sentence in sentences:
        word_count = len(sentence.split())
        if current_len + word_count > max_tokens and current:
            chunks.append(" ".join(current))
            current = []
            current_len = 0
        current.append(sentence)
        current_len += word_count

    if current:
        chunks.append(" ".join(current))

    return chunks


def summarize_text(text: str) -> str:
    """Generate a concise summary of the given text.

    Handles long texts by chunking, summarizing each chunk,
    then merging chunk summaries into a final summary.
    """
    if not text.strip():
        return ""

    pipe = _load_summarizer()
    chunks = _chunk_text(text)

    if len(chunks) == 1:
        result = pipe(
            chunks[0],
            max_length=settings.max_summary_length,
            min_length=settings.min_summary_length,
            do_sample=False,
        )
        return result[0]["summary_text"]

    # Hierarchical: summarize chunks, then summarize summaries
    chunk_summaries = []
    for chunk in chunks:
        result = pipe(
            chunk,
            max_length=settings.max_summary_length,
            min_length=min(settings.min_summary_length, 30),
            do_sample=False,
        )
        chunk_summaries.append(result[0]["summary_text"])

    merged = " ".join(chunk_summaries)
    merged_chunks = _chunk_text(merged)

    if len(merged_chunks) == 1:
        result = pipe(
            merged_chunks[0],
            max_length=settings.max_summary_length,
            min_length=settings.min_summary_length,
            do_sample=False,
        )
        return result[0]["summary_text"]

    return merged


def generate_chapters(
    transcript: TranscriptResult,
    scenes: list[SceneInfo],
) -> list[Chapter]:
    """Generate chapters by aligning scene boundaries with transcript segments.

    Groups transcript segments by scene, summarizes each group,
    and generates a descriptive title for each chapter.
    """
    if not scenes or not transcript.segments:
        return []

    pipe = _load_summarizer()
    chapters: list[Chapter] = []

    # Merge small scenes into chapters of at least 30s
    merged_boundaries: list[tuple[float, float]] = []
    current_start = scenes[0].start_time
    current_end = scenes[0].end_time

    for scene in scenes[1:]:
        if current_end - current_start < 30.0:
            current_end = scene.end_time
        else:
            merged_boundaries.append((current_start, current_end))
            current_start = scene.start_time
            current_end = scene.end_time
    merged_boundaries.append((current_start, current_end))

    for idx, (start, end) in enumerate(merged_boundaries, 1):
        # Gather transcript segments within this time range
        chapter_segments = [
            seg
            for seg in transcript.segments
            if seg.start >= start - 1.0 and seg.end <= end + 1.0
        ]

        if not chapter_segments:
            continue

        chapter_text = " ".join(s.text for s in chapter_segments)

        # Generate summary for the chapter
        if len(chapter_text.split()) > 20:
            try:
                result = pipe(
                    chapter_text,
                    max_length=80,
                    min_length=15,
                    do_sample=False,
                )
                summary = result[0]["summary_text"]
            except Exception:
                summary = chapter_text[:200]
        else:
            summary = chapter_text

        # Generate title from first ~10 words of summary
        title_words = summary.split()[:8]
        title = " ".join(title_words).rstrip(".,;:")
        if len(title) > 60:
            title = title[:57] + "..."

        chapters.append(
            Chapter(
                title=f"Chapter {idx}: {title}",
                start_time=round(start, 2),
                end_time=round(end, 2),
                summary=summary,
            )
        )

    logger.info("Generated %d chapters", len(chapters))
    return chapters


def extract_key_takeaways(text: str) -> list[str]:
    """Extract key takeaway bullet points from the transcript."""
    pipe = _load_summarizer()
    chunks = _chunk_text(text, max_tokens=512)
    takeaways: list[str] = []

    for chunk in chunks[:5]:  # Limit to first 5 chunks
        if len(chunk.split()) < 15:
            continue
        try:
            result = pipe(chunk, max_length=60, min_length=10, do_sample=False)
            point = result[0]["summary_text"].strip()
            if point and point not in takeaways:
                takeaways.append(point)
        except Exception:
            continue

    return takeaways[:8]  # Cap at 8 takeaways


def extract_topics(text: str) -> list[str]:
    """Extract main topics discussed in the video.

    Uses a simple keyword frequency approach for topic extraction.
    """
    import string
    from collections import Counter

    # Common stop words
    stop_words = {
        "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
        "of", "with", "by", "from", "is", "it", "that", "this", "was", "are",
        "be", "has", "had", "have", "not", "they", "we", "you", "he", "she",
        "can", "will", "just", "do", "so", "up", "if", "about", "out", "its",
        "what", "which", "their", "there", "been", "would", "could", "also",
        "more", "some", "very", "when", "than", "other", "into", "then",
        "these", "most", "like", "one", "two", "all", "how", "said", "were",
        "did", "get", "got", "him", "her", "them", "our", "my", "your",
        "i", "me", "us", "no", "yes", "as", "who", "may", "much",
    }

    words = text.lower().translate(str.maketrans("", "", string.punctuation)).split()
    filtered = [w for w in words if w not in stop_words and len(w) > 3]
    counter = Counter(filtered)

    topics = [word.capitalize() for word, _ in counter.most_common(10)]
    return topics


def generate_title(summary: str) -> str:
    """Generate a descriptive title from the summary."""
    # Take the first sentence or first 10 words
    first_sentence = summary.split(".")[0].strip()
    words = first_sentence.split()[:10]
    title = " ".join(words)
    if len(title) > 80:
        title = title[:77] + "..."
    return title


def build_full_summary(
    transcript: TranscriptResult,
    scenes: list[SceneInfo],
    chapters: list[Chapter],
    custom_prompt: str | None = None,
) -> SummaryResult:
    """Build the complete summary result with all components.

    If custom_prompt is provided, it's prepended to the text to guide
    the summarizer towards specific aspects of the content.
    """
    full_text = transcript.full_text

    text_for_summary = full_text
    if custom_prompt:
        text_for_summary = f"{custom_prompt}\n\n{full_text}"

    summary = summarize_text(text_for_summary)
    title = generate_title(summary)
    takeaways = extract_key_takeaways(full_text)
    topics = extract_topics(full_text)

    # Key moments from chapter starts
    key_moments = []
    for ch in chapters:
        key_moments.append(
            KeyMoment(
                timestamp=ch.start_time,
                description=ch.summary[:120],
                importance_score=0.7,
            )
        )

    return SummaryResult(
        title=title,
        summary=summary,
        key_takeaways=takeaways,
        topics=topics,
        key_moments=key_moments,
    )
