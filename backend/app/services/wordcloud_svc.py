"""Generate word cloud data from transcript text."""

import re
from collections import Counter

from app.utils.logger import get_logger

logger = get_logger(__name__)

STOP_WORDS = frozenset(
    {
        "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for",
        "of", "with", "by", "from", "is", "it", "its", "this", "that", "was",
        "are", "were", "be", "been", "being", "have", "has", "had", "do",
        "does", "did", "will", "would", "could", "should", "may", "might",
        "can", "shall", "not", "no", "so", "if", "then", "than", "too",
        "very", "just", "about", "up", "out", "all", "also", "as", "into",
        "more", "some", "such", "there", "their", "them", "they", "we",
        "our", "he", "she", "him", "her", "his", "my", "me", "i", "you",
        "your", "what", "which", "who", "whom", "how", "when", "where",
        "why", "each", "every", "any", "both", "few", "most", "other",
        "am", "here", "only", "over", "under", "after", "before", "between",
        "through", "during", "because", "while", "since", "until", "against",
        "like", "oh", "um", "uh", "well", "yeah", "yes", "okay", "ok",
        "right", "know", "think", "going", "one", "two", "get", "got",
        "thing", "things", "really", "actually", "basically", "literally",
        "said", "say", "says", "much", "many", "even", "still", "already",
    }
)


def _tokenize(text: str) -> list[str]:
    """Lowercase, strip punctuation, split into words."""
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s'-]", " ", text)
    return [w.strip("'-") for w in text.split() if len(w.strip("'-")) > 2]


def generate_word_frequencies(
    transcript_text: str,
    max_words: int = 100,
    min_frequency: int = 2,
) -> list[dict]:
    """Produce word frequency data for a word cloud.

    Returns list of {"word": str, "count": int, "weight": float}
    sorted by count descending.
    """
    tokens = _tokenize(transcript_text)
    tokens = [t for t in tokens if t not in STOP_WORDS]

    counts = Counter(tokens)

    # Filter rare words and cap at max
    filtered = [
        (word, count) for word, count in counts.most_common(max_words * 2)
        if count >= min_frequency
    ][:max_words]

    if not filtered:
        return []

    max_count = filtered[0][1]
    result = [
        {
            "word": word,
            "count": count,
            "weight": round(count / max_count, 3),
        }
        for word, count in filtered
    ]

    logger.info("Word cloud: %d unique words (top: %s)", len(result), result[0]["word"] if result else "")
    return result
