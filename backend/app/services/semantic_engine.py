"""Optional shared semantic infrastructure with deterministic fallbacks."""

import logging
from functools import lru_cache
from typing import Iterable, List


logger = logging.getLogger("academia_iq.semantic")


@lru_cache(maxsize=1)
def get_embedding_model():
    """Load the configured sentence-transformer once; return None when unavailable."""
    try:
        from sentence_transformers import SentenceTransformer
        from app.core.config import settings

        model = SentenceTransformer(settings.SEMANTIC_MODEL)
        logger.info("Loaded shared embedding model %s", settings.SEMANTIC_MODEL)
        return model
    except Exception as exc:
        logger.warning("Sentence-transformer unavailable; using TF-IDF fallback: %s", exc)
        return None


def embed_texts(texts: Iterable[str]) -> List[List[float]] | None:
    """Generate normalized sentence embeddings when the optional model is available."""
    model = get_embedding_model()
    if model is None:
        return None
    try:
        vectors = model.encode(list(texts), normalize_embeddings=True, show_progress_bar=False)
        return [vector.astype(float).tolist() for vector in vectors]
    except Exception as exc:
        logger.warning("Embedding generation failed; using TF-IDF fallback: %s", exc)
        return None
