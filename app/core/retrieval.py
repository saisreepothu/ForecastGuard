from collections import defaultdict
import math
from typing import Any

from app.core.document_store import tokenize
from app.core.models import DocumentChunk


class HybridRetriever:
    def __init__(self, chunks: list[DocumentChunk]) -> None:
        self.chunks = chunks
        self.corpus_tokens = [tokenize(chunk.text) for chunk in chunks]
        self.doc_freqs = _document_frequencies(self.corpus_tokens)
        self.avg_doc_len = sum(len(tokens) for tokens in self.corpus_tokens) / max(len(self.corpus_tokens), 1)
        self.term_vectors = [_tf_vector(tokens) for tokens in self.corpus_tokens]

    def search(
        self,
        query: str,
        *,
        filters: dict[str, Any] | None = None,
        top_k: int = 12,
    ) -> list[tuple[DocumentChunk, float]]:
        if not self.chunks:
            return []

        filters = {k: v for k, v in (filters or {}).items() if v not in (None, "", "All")}
        allowed = [idx for idx, chunk in enumerate(self.chunks) if _matches_filters(chunk, filters)]
        if not allowed:
            return []

        query_tokens = tokenize(query)
        query_vector = _tf_vector(query_tokens)
        bm25_scores = [
            _bm25_score(query_tokens, tokens, self.doc_freqs, len(self.corpus_tokens), self.avg_doc_len)
            for tokens in self.corpus_tokens
        ]
        vector_scores = [_cosine(query_vector, vector) for vector in self.term_vectors]

        bm25_norm = _normalize(bm25_scores)
        vector_norm = _normalize(vector_scores)
        combined = defaultdict(float)
        for idx in allowed:
            combined[idx] = 0.55 * bm25_norm[idx] + 0.45 * vector_norm[idx]

        ranked = sorted(combined.items(), key=lambda item: item[1], reverse=True)[:top_k]
        return [(self.chunks[idx], float(score)) for idx, score in ranked]


def rerank(query: str, results: list[tuple[DocumentChunk, float]], top_k: int = 6) -> list[tuple[DocumentChunk, float]]:
    query_terms = set(tokenize(query))
    reranked: list[tuple[DocumentChunk, float]] = []
    for chunk, base_score in results:
        terms = set(tokenize(chunk.text))
        overlap = len(query_terms & terms) / max(len(query_terms), 1)
        finance_boost = sum(
            0.04
            for term in ("revenue", "growth", "risk", "inflation", "interest", "guidance", "unemployment", "gdp")
            if term in terms
        )
        recency_boost = 0.03 if (chunk.metadata.get("year") or 0) >= 2023 else 0
        reranked.append((chunk, base_score + overlap + finance_boost + recency_boost))
    return sorted(reranked, key=lambda item: item[1], reverse=True)[:top_k]


def _matches_filters(chunk: DocumentChunk, filters: dict[str, Any]) -> bool:
    for key, expected in filters.items():
        actual = chunk.metadata.get(key)
        if actual is None:
            return False
        if str(actual).lower() != str(expected).lower():
            return False
    return True


def _normalize(scores: list[float]) -> list[float]:
    max_score = max(scores) if scores else 0.0
    if max_score <= 0:
        return [0.0 for _ in scores]
    return [score / max_score for score in scores]


def _document_frequencies(corpus: list[list[str]]) -> dict[str, int]:
    freqs: dict[str, int] = defaultdict(int)
    for tokens in corpus:
        for token in set(tokens):
            freqs[token] += 1
    return freqs


def _tf_vector(tokens: list[str]) -> dict[str, float]:
    vector: dict[str, float] = defaultdict(float)
    for token in tokens:
        vector[token] += 1.0
    length = math.sqrt(sum(value * value for value in vector.values())) or 1.0
    return {key: value / length for key, value in vector.items()}


def _cosine(left: dict[str, float], right: dict[str, float]) -> float:
    if len(left) > len(right):
        left, right = right, left
    return sum(weight * right.get(term, 0.0) for term, weight in left.items())


def _bm25_score(
    query_tokens: list[str],
    doc_tokens: list[str],
    doc_freqs: dict[str, int],
    doc_count: int,
    avg_doc_len: float,
) -> float:
    k1 = 1.5
    b = 0.75
    doc_len = len(doc_tokens)
    term_counts: dict[str, int] = defaultdict(int)
    for token in doc_tokens:
        term_counts[token] += 1

    score = 0.0
    for token in query_tokens:
        df = doc_freqs.get(token, 0)
        if df == 0:
            continue
        idf = math.log(1 + (doc_count - df + 0.5) / (df + 0.5))
        freq = term_counts.get(token, 0)
        denom = freq + k1 * (1 - b + b * doc_len / max(avg_doc_len, 1))
        score += idf * (freq * (k1 + 1)) / max(denom, 1e-9)
    return score
