from pathlib import Path
from typing import Iterable


class DocumentLoader:
    SUPPORTED_SUFFIXES = {".txt", ".md"}

    def load_file(self, path: str | Path) -> list[dict]:
        file_path = Path(path)
        if not file_path.exists():
            raise FileNotFoundError(f"Document not found: {file_path}")
        if file_path.suffix.lower() not in self.SUPPORTED_SUFFIXES:
            raise ValueError(f"Unsupported document type: {file_path.suffix}")

        text = file_path.read_text(encoding="utf-8")
        return self.chunk_text(text, source=str(file_path))

    def load_directory(self, path: str | Path) -> list[dict]:
        directory = Path(path)
        if not directory.exists():
            raise FileNotFoundError(f"Directory not found: {directory}")

        documents = []
        for file_path in sorted(directory.rglob("*")):
            if file_path.is_file() and file_path.suffix.lower() in self.SUPPORTED_SUFFIXES:
                documents.extend(self.load_file(file_path))
        return documents

    def chunk_text(
        self,
        text: str,
        source: str = "inline",
        chunk_size: int = 500,
        overlap: int = 50,
    ) -> list[dict]:
        if chunk_size <= 0:
            raise ValueError("chunk_size must be greater than zero")
        if overlap < 0 or overlap >= chunk_size:
            raise ValueError("overlap must be non-negative and smaller than chunk_size")

        normalized = " ".join(text.split())
        if not normalized:
            return []

        chunks = []
        start = 0
        while start < len(normalized):
            end = min(start + chunk_size, len(normalized))
            chunk = normalized[start:end].strip()
            if chunk:
                chunks.append({
                    "text": chunk,
                    "source": source,
                    "chunk_index": len(chunks),
                })
            if end == len(normalized):
                break
            start = end - overlap
        return chunks