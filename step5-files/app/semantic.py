"""Step 2.1 - semantic similarity between a resume and job descriptions.

Uses Sentence Transformers (all-MiniLM-L6-v2) when the model is available,
otherwise falls back to TF-IDF so the app and tests still work offline.
"""
import os

import numpy as np

_MODEL = None
_MODEL_FAILED = False
MODEL_NAME = "all-MiniLM-L6-v2"


def _get_model():
    global _MODEL, _MODEL_FAILED
    if os.getenv("EMBEDDING_BACKEND") == "hash":  # low-memory hosts: skip the neural model
        return None
    if _MODEL is None and not _MODEL_FAILED:
        try:
            from sentence_transformers import SentenceTransformer
            _MODEL = SentenceTransformer(MODEL_NAME)
        except Exception:
            _MODEL_FAILED = True
    return _MODEL


def job_text(job: dict) -> str:
    return f"{job['title']}. Requires: {', '.join(job['required'])}. Nice to have: {', '.join(job['nice_to_have'])}."


def similarities(resume_text: str, job_texts: list[str]) -> tuple[list[float], str]:
    """Return (cosine similarity per job in 0..1, backend name)."""
    model = _get_model()
    if model is not None:
        vecs = model.encode([resume_text] + job_texts, normalize_embeddings=True)
        sims = vecs[1:] @ vecs[0]
        backend = MODEL_NAME
    else:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity
        m = TfidfVectorizer(stop_words="english").fit_transform([resume_text] + job_texts)
        sims = cosine_similarity(m[0], m[1:])[0]
        backend = "tfidf-fallback"
    return [float(max(0.0, min(1.0, s))) for s in np.asarray(sims)], backend


def embed(texts: list[str]) -> tuple[np.ndarray, str]:
    """Fixed-size, L2-normalised embeddings. Falls back to hashed n-grams offline."""
    model = _get_model()
    if model is not None:
        return np.asarray(model.encode(texts, normalize_embeddings=True)), MODEL_NAME
    from sklearn.feature_extraction.text import HashingVectorizer
    hv = HashingVectorizer(n_features=384, alternate_sign=False, norm="l2",
                           stop_words="english", ngram_range=(1, 2))
    return hv.transform(texts).toarray(), "hash-fallback"
