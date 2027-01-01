"""Sentiment analysis across video timeline."""

from app.core.config import settings
from app.models.schemas import TranscriptSegment
from app.utils.logger import get_logger

logger = get_logger(__name__)

_classifier = None


def _load_classifier():
    """Lazy-load the sentiment analysis pipeline."""
    global _classifier
    if _classifier is None:
        from transformers import pipeline

        logger.info("Loading sentiment model: %s", settings.sentiment_model)
        _classifier = pipeline(
            "sentiment-analysis",
            model=settings.sentiment_model,
            top_k=None,
            device=-1,
        )
        logger.info("Sentiment model loaded")
    return _classifier


def analyze_sentiment(segments: list[TranscriptSegment]) -> list[dict]:
    """Analyze sentiment for each transcript segment.

    Returns list of:
        {"start": float, "end": float, "label": str, "scores": dict}
    """
    if not segments:
        return []

    pipe = _load_classifier()
    results = []

    # Process in batches of 16 for efficiency
    batch_size = 16
    texts = [seg.text for seg in segments]

    for i in range(0, len(texts), batch_size):
        batch_texts = texts[i : i + batch_size]
        batch_segments = segments[i : i + batch_size]

        try:
            predictions = pipe(batch_texts, truncation=True, max_length=512)

            for seg, pred in zip(batch_segments, predictions):
                # pred is a list of dicts: [{"label": "positive", "score": 0.95}, ...]
                scores = {p["label"].lower(): round(p["score"], 3) for p in pred}
                best = max(pred, key=lambda x: x["score"])

                results.append(
                    {
                        "start": seg.start,
                        "end": seg.end,
                        "label": best["label"].lower(),
                        "score": round(best["score"], 3),
                        "scores": scores,
                    }
                )
        except Exception as e:
            logger.warning("Sentiment batch %d failed: %s", i, e)
            for seg in batch_segments:
                results.append(
                    {
                        "start": seg.start,
                        "end": seg.end,
                        "label": "neutral",
                        "score": 0.5,
                        "scores": {"neutral": 0.5},
                    }
                )

    logger.info("Sentiment analysis complete: %d segments", len(results))
    return results


def compute_sentiment_summary(timeline: list[dict]) -> dict:
    """Compute aggregate sentiment statistics from the timeline."""
    if not timeline:
        return {"overall": "neutral", "distribution": {}, "trend": []}

    # Distribution
    label_counts: dict[str, int] = {}
    for entry in timeline:
        label = entry["label"]
        label_counts[label] = label_counts.get(label, 0) + 1

    total = len(timeline)
    distribution = {k: round(v / total, 3) for k, v in label_counts.items()}

    # Overall sentiment
    overall = max(label_counts, key=label_counts.get)

    # Trend: average sentiment score in 10 time buckets
    sorted_entries = sorted(timeline, key=lambda x: x["start"])
    bucket_size = max(1, len(sorted_entries) // 10)
    trend = []
    for i in range(0, len(sorted_entries), bucket_size):
        bucket = sorted_entries[i : i + bucket_size]
        avg_score = sum(e["score"] for e in bucket) / len(bucket)
        mid_time = (bucket[0]["start"] + bucket[-1]["end"]) / 2
        dominant = max(
            set(e["label"] for e in bucket),
            key=lambda lbl: sum(1 for e in bucket if e["label"] == lbl),
        )
        trend.append(
            {
                "time": round(mid_time, 1),
                "score": round(avg_score, 3),
                "label": dominant,
            }
        )

    return {"overall": overall, "distribution": distribution, "trend": trend}
