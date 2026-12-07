"""Document ingestion: read source files and give each one a content-hash identity."""

from __future__ import annotations

import hashlib
from pathlib import Path

from .models import SourceDocument

SUPPORTED_SUFFIXES = frozenset({".md", ".txt"})


def ingest_file(path: Path, root: Path) -> SourceDocument:
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    return SourceDocument(
        doc_id=f"doc-{digest[:12]}",
        path=path.relative_to(root).as_posix(),
        sha256=digest,
        text=raw.decode("utf-8"),
    )


def ingest_directory(root: Path) -> list[SourceDocument]:
    """Ingest every supported file under *root*, in a deterministic order.

    Two files with identical content would share a doc_id, which would make
    provenance ambiguous, so that case is rejected.
    """
    root = Path(root)
    if not root.is_dir():
        raise NotADirectoryError(f"input directory does not exist: {root}")

    files = sorted(
        p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in SUPPORTED_SUFFIXES
    )
    docs = [ingest_file(p, root) for p in files]

    seen: dict[str, str] = {}
    for doc in docs:
        if doc.doc_id in seen:
            raise ValueError(
                f"identical content in {seen[doc.doc_id]} and {doc.path}; "
                "provenance would be ambiguous"
            )
        seen[doc.doc_id] = doc.path
    return docs
