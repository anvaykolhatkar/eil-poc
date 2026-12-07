import pytest

from eil.ingest import ingest_directory


def test_ingests_supported_files_in_sorted_order(tmp_path):
    (tmp_path / "b.md").write_text("# B", encoding="utf-8")
    (tmp_path / "a.txt").write_text("A", encoding="utf-8")
    (tmp_path / "image.png").write_bytes(b"\x89PNG")
    sub = tmp_path / "nested"
    sub.mkdir()
    (sub / "c.md").write_text("C", encoding="utf-8")

    docs = ingest_directory(tmp_path)

    assert [d.path for d in docs] == ["a.txt", "b.md", "nested/c.md"]


def test_doc_id_is_derived_from_content(tmp_path):
    (tmp_path / "x.md").write_text("same", encoding="utf-8")
    first = ingest_directory(tmp_path)[0]

    (tmp_path / "x.md").write_text("changed", encoding="utf-8")
    second = ingest_directory(tmp_path)[0]

    assert first.doc_id.startswith("doc-")
    assert first.doc_id != second.doc_id
    assert first.sha256 != second.sha256


def test_identical_content_is_rejected(tmp_path):
    (tmp_path / "one.md").write_text("same text", encoding="utf-8")
    (tmp_path / "two.md").write_text("same text", encoding="utf-8")

    with pytest.raises(ValueError, match="provenance would be ambiguous"):
        ingest_directory(tmp_path)


def test_missing_directory_is_rejected(tmp_path):
    with pytest.raises(NotADirectoryError):
        ingest_directory(tmp_path / "nope")
