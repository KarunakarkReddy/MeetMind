from functools import lru_cache
from app.config import settings


@lru_cache(maxsize=1)
def get_embedding_model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(settings.embedding_model)


def encode_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    return get_embedding_model().encode(texts, normalize_embeddings=True).tolist()


@lru_cache(maxsize=1)
def get_reranker():
    from sentence_transformers import CrossEncoder
    return CrossEncoder(settings.reranker_model)


def rerank(query: str, documents: list[dict]) -> list[dict]:
    if not documents:
        return documents
    scores = get_reranker().predict([(query, item["text"]) for item in documents])
    ranked = []
    for item, score in zip(documents, scores):
        enriched = dict(item)
        enriched["rerank_score"] = float(score)
        ranked.append(enriched)
    return sorted(ranked, key=lambda item: item["rerank_score"], reverse=True)
