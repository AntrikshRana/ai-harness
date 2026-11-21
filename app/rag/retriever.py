from .document_loader import DocumentLoader
from .embeddings import HashEmbedding
from .vector_store import InMemoryVectorStore


class Retriever:
    def __init__(
        self,
        store: InMemoryVectorStore | None = None,
        embedding: HashEmbedding | None = None,
        loader: DocumentLoader | None = None,
    ):
        self.store = store or InMemoryVectorStore()
        self.embedding = embedding or HashEmbedding()
        self.loader = loader or DocumentLoader()

    def ingest_text(self, text: str, source: str = "inline") -> int:
        documents = self.loader.chunk_text(text, source=source)
        if not documents:
            return 0
        embeddings = self.embedding.embed_many(
            [document["text"] for document in documents]
        )
        self.store.add(documents, embeddings)
        return len(documents)

    def ingest_file(self, path: str) -> int:
        documents = self.loader.load_file(path)
        if not documents:
            return 0
        embeddings = self.embedding.embed_many(
            [document["text"] for document in documents]
        )
        self.store.add(documents, embeddings)
        return len(documents)

    def ingest_directory(self, path: str) -> int:
        documents = self.loader.load_directory(path)
        if not documents:
            return 0
        embeddings = self.embedding.embed_many(
            [document["text"] for document in documents]
        )
        self.store.add(documents, embeddings)
        return len(documents)

    def retrieve(self, query: str, top_k: int = 3) -> list[dict]:
        query_embedding = self.embedding.embed(query)
        return self.store.search(query_embedding, top_k=top_k)

    def build_context(self, query: str, top_k: int = 3) -> str:
        matches = self.retrieve(query, top_k=top_k)
        if not matches:
            return ""
        sections = [
            f"[Source: {match['source']}]\n{match['text']}"
            for match in matches
        ]
        return "\n\n".join(sections)