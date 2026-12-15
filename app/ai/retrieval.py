import uuid
from functools import lru_cache
import chromadb
from app.config import settings
from app.ai.embeddings import encode_texts, rerank


@lru_cache(maxsize=1)
def _collection():
    client = chromadb.PersistentClient(path=str(settings.chroma_dir))
    return client.get_or_create_collection(name="meeting_chunks", metadata={"hnsw:space": "cosine"})


def _pack(items: list[dict]) -> dict:
    return {
        "text": " ".join(item.get("text", "") for item in items),
        "start": float(items[0].get("start", 0)),
        "end": float(items[-1].get("end", 0)),
    }


def _make_chunks(segments: list[dict], max_chars: int = 900) -> list[dict]:
    chunks, current, current_chars = [], [], 0
    for segment in segments:
        text = str(segment.get("text", "")).strip()
        if not text:
            continue
        if current and current_chars + len(text) > max_chars:
            chunks.append(_pack(current))
            current, current_chars = [], 0
        current.append(segment)
        current_chars += len(text)
    if current:
        chunks.append(_pack(current))
    return chunks


def index_meeting(meeting_id: str, segments: list[dict]) -> int:
    chunks = _make_chunks(segments)
    if not chunks:
        return 0
    collection = _collection()
    existing = collection.get(where={"meeting_id": meeting_id})
    if existing and existing.get("ids"):
        collection.delete(ids=existing["ids"])
    collection.add(
        ids=[str(uuid.uuid4()) for _ in chunks],
        documents=[chunk["text"] for chunk in chunks],
        embeddings=encode_texts([chunk["text"] for chunk in chunks]),
        metadatas=[
            {"meeting_id": meeting_id, "start": chunk["start"], "end": chunk["end"]}
            for chunk in chunks
        ],
    )
    return len(chunks)


def search_meeting(meeting_id: str, question: str, top_k: int = 6) -> list[dict]:
    result = _collection().query(
        query_embeddings=encode_texts([question]),
        n_results=top_k,
        where={"meeting_id": meeting_id},
        include=["documents", "metadatas", "distances"],
    )
    docs = []
    for text, metadata, distance in zip(
        result.get("documents", [[]])[0],
        result.get("metadatas", [[]])[0],
        result.get("distances", [[]])[0],
    ):
        docs.append({
            "text": text,
            "start": metadata.get("start", 0),
            "end": metadata.get("end", 0),
            "distance": distance,
        })
    return rerank(question, docs) if settings.enable_reranker and docs else docs
