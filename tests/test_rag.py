import tempfile
from pathlib import Path

from app.rag.document_loader import DocumentLoader
from app.rag.embeddings import HashEmbedding
from app.rag.retriever import Retriever
from app.rag.vector_store import InMemoryVectorStore


def test_document_loader_chunks_text():
    loader = DocumentLoader()

    documents = loader.chunk_text("One two three four", chunk_size=7, overlap=2)

    assert documents
    assert all(document["source"] == "inline" for document in documents)


def test_document_loader_reads_markdown(tmp_path):
    document = tmp_path / "notes.md"
    document.write_text("# Harness\nRAG retrieves relevant context.", encoding="utf-8")
    loader = DocumentLoader()

    documents = loader.load_file(document)

    assert len(documents) == 1
    assert "RAG retrieves" in documents[0]["text"]


def test_hash_embedding_is_normalized():
    embedding = HashEmbedding()

    vector = embedding.embed("adaptive multi llm harness")

    assert len(vector) == 384
    assert abs(sum(value * value for value in vector) - 1.0) < 0.01


def test_retriever_returns_matching_context():
    retriever = Retriever()
    retriever.ingest_text(
        "The adaptive harness routes coding tasks to the GPT model.",
        source="project.md",
    )

    matches = retriever.retrieve("coding model routing")

    assert matches
    assert matches[0]["source"] == "project.md"
    assert "GPT" in matches[0]["text"]


def test_vector_store_rejects_empty_embedding():
    store = InMemoryVectorStore()

    try:
        store.add([{"text": "hello"}], [[]])
    except ValueError:
        pass
    else:
        raise AssertionError("Expected ValueError")