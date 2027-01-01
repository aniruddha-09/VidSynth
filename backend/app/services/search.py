"""Semantic search within video content using sentence embeddings."""

import json
from pathlib import Path

import numpy as np

from app.core.config import settings
from app.models.schemas import TranscriptSegment
from app.utils.logger import get_logger

logger = get_logger(__name__)

_model = None


def _load_model():
    """Lazy-load the sentence transformer model."""
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer

        logger.info("Loading embedding model: %s", settings.embedding_model)
        _model = SentenceTransformer(settings.embedding_model)
        logger.info("Embedding model loaded")
    return _model


def build_index(
    segments: list[TranscriptSegment], output_dir: Path
) -> dict:
    """Build a FAISS index from transcript segments.

    Saves embeddings and metadata to output_dir for later search.
    Returns metadata dict with segment count and dimension.
    """
    if not segments:
        return {"count": 0, "dimension": 0}

    import faiss

    model = _load_model()

    texts = [seg.text for seg in segments]
    embeddings = model.encode(texts, show_progress_bar=False, normalize_embeddings=True)
    embeddings = np.array(embeddings, dtype=np.float32)

    dimension = embeddings.shape[1]

    # Build FAISS index (inner product for normalized vectors = cosine similarity)
    index = faiss.IndexFlatIP(dimension)
    index.add(embeddings)

    # Save index and metadata
    index_path = output_dir / "search_index.faiss"
    meta_path = output_dir / "search_meta.json"

    faiss.write_index(index, str(index_path))

    meta = [
        {"start": seg.start, "end": seg.end, "text": seg.text}
        for seg in segments
    ]
    with open(meta_path, "w") as f:
        json.dump(meta, f)

    logger.info("Search index built: %d segments, %d dimensions", len(segments), dimension)
    return {"count": len(segments), "dimension": dimension}


def search_transcript(
    query: str, output_dir: Path, top_k: int = 10
) -> list[dict]:
    """Search the transcript using semantic similarity.

    Returns top-k matching segments with similarity scores.
    """
    import faiss

    index_path = output_dir / "search_index.faiss"
    meta_path = output_dir / "search_meta.json"

    if not index_path.exists() or not meta_path.exists():
        return []

    model = _load_model()

    # Load index and metadata
    index = faiss.read_index(str(index_path))
    with open(meta_path) as f:
        meta = json.load(f)

    # Encode query
    query_vec = model.encode([query], normalize_embeddings=True)
    query_vec = np.array(query_vec, dtype=np.float32)

    # Search
    k = min(top_k, index.ntotal)
    scores, indices = index.search(query_vec, k)

    results = []
    for score, idx in zip(scores[0], indices[0]):
        if idx < 0 or idx >= len(meta):
            continue
        segment = meta[idx]
        results.append(
            {
                "start": segment["start"],
                "end": segment["end"],
                "text": segment["text"],
                "score": round(float(score), 4),
            }
        )

    logger.info("Search for '%s': %d results", query[:50], len(results))
    return results
