import math
from typing import Iterable


class InMemoryVectorStore:
    def __init__(self):
        self._records: list[dict] = []

    def add(self, documents: Iterable[dict], embeddings: Iterable[list[float]]) -> None:
        for document, embedding in zip(documents, embeddings):
            if len(embedding) == 0:
                raise ValueError("Embedding cannot be empty")
            self._records.append({
                "text": document["text"],
                "source": document.get("source", "inline"),
                "chunk_index": document.get("chunk_index", 0),
                "embedding": embedding,
            })

    def search(self, query_embedding: list[float], top_k: int = 3) -> list[dict]:
        if top_k <= 0:
            return []
        if not self._records:
            return []

        matches = []
        query_magnitude = math.sqrt(
            sum(value * value for value in query_embedding)
        )
        for record in self._records:
            embedding = record["embedding"]
            if len(embedding) != len(query_embedding):
                continue
            score = sum(
                left * right
                for left, right in zip(query_embedding, embedding)
            )
            if query_magnitude:
                score /= query_magnitude
            matches.append({
                "text": record["text"],
                "source": record["source"],
                "chunk_index": record["chunk_index"],
                "score": score,
            })

        matches.sort(key=lambda item: item["score"], reverse=True)
        return matches[:top_k]

    def clear(self) -> None:
        self._records.clear()

    def __len__(self) -> int:
        return len(self._records)