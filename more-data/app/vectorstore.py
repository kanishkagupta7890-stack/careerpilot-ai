"""Step 2.2 - ChromaDB vector store for job descriptions."""
import re
from pathlib import Path

import chromadb

from .matcher import load_jobs
from .semantic import embed, job_text

DB_PATH = str(Path(__file__).resolve().parent.parent / "chroma_db")


def _collection(path: str = DB_PATH):
    """One collection per embedding backend, so vectors of different models never mix."""
    _, backend = embed(["probe"])
    name = "jobs_" + re.sub(r"[^a-zA-Z0-9]+", "_", backend).strip("_")
    client = chromadb.PersistentClient(path=path)
    return client.get_or_create_collection(name, metadata={"hnsw:space": "cosine"})


def index_jobs(jobs: list[dict] | None = None, path: str = DB_PATH) -> int:
    jobs = jobs or load_jobs()
    col = _collection(path)
    texts = [job_text(j) for j in jobs]
    vecs, _ = embed(texts)
    col.upsert(
        ids=[str(j["id"]) for j in jobs],
        embeddings=vecs.tolist(),
        documents=texts,
        metadatas=[{"title": j["title"], "company": j["company"], "role_family": j["role_family"]} for j in jobs],
    )
    return len(jobs)


def search_jobs(resume_text: str, k: int = 5, family: str | None = None, path: str = DB_PATH) -> list[dict]:
    col = _collection(path)
    if col.count() != len(load_jobs()):
        index_jobs(path=path)
    vec, _ = embed([resume_text])
    res = col.query(query_embeddings=vec.tolist(), n_results=min(k, col.count()),
                    where={"role_family": family} if family else None)
    return [
        {"id": int(i), **meta, "semantic_percent": round(100 * max(0.0, 1 - dist))}
        for i, meta, dist in zip(res["ids"][0], res["metadatas"][0], res["distances"][0])
    ]
