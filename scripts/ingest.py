import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.rag.retriever import Retriever


def main():
    retriever = Retriever()
    raw_chunks = retriever.ingest_directory("data/raw")
    sample_chunks = retriever.ingest_directory("data/sample")
    print(
        f"Ingested {raw_chunks + sample_chunks} chunks "
        f"(raw={raw_chunks}, sample={sample_chunks})"
    )


if __name__ == "__main__":
    main()