# 04 — Provenance and Traceability

Traceability is the most important property of the EIL. Every fact in every output must lead back to a place in a source document. This document defines how that works.

## 1. The provenance record

Each fact carries one or more provenance records:

| Field | Meaning | Example |
|---|---|---|
| `doc_id` | Identity of the source document, from its content hash | `doc-fcfe1e3b79a4` |
| `start`, `end` | Character offsets in the document text (end-exclusive) | `105`, `172` |
| `excerpt` | The matched text, stripped of surrounding whitespace | `- **Customer Record** [Data Asset]: Personal data about a customer.` |
| `extractor` | Name of the component that produced the fact | `rule-extractor` |
| `extractor_version` | Version of that component | `0.1.0` |

The document record in `model.json` maps each `doc_id` to its relative `path` and full `sha256`.

## 2. Identity of source documents

- `doc_id` is `doc-` plus the first 12 hex digits of the SHA-256 of the file bytes.
- Editing a document creates a new `doc_id`. Old facts are not silently attached to the new text; they disappear on rebuild, which is the intended behaviour for a full rebuild (Q11).
- Two files with identical bytes are rejected, because their provenance would be ambiguous.

## 3. Why offsets, not line numbers

Character offsets are exact and easy to verify: `text[start:end]` must produce the stored excerpt. The test suite checks this for every extractor path (`tests/test_extract.py::test_provenance_offsets_point_back_into_source_text`). Line numbers are derived later for display if needed.

## 4. Which facts accumulate provenance

| Fact | Provenance sources |
|---|---|
| Concept | Its definition line, plus every relationship in which it is mentioned, in any document |
| Relationship | The sentence that states it |
| Rule | The sentence that states it; merged across documents when the statement is identical |
| Placeholder concept (`Unclassified`) | The relationship that first mentioned it |

## 5. Tracing a result to its source

Given a graph edge, the chain back to text is:

1. Find the edge in `graph.json`. Its `properties.provenance` is a JSON list.
2. Each entry gives `doc_id` and offsets.
3. Look up `doc_id` in `model.json` → `sources` to get the file path and hash.
4. Open the file, check its SHA-256 matches, and read `text[start:end]`.

From the command line:

```bash
eil query --graph build/graph.json --provenance customer-record
```

This prints the provenance list for the concept.

## 6. Integrity checks

- **Excerpt check:** `tests/test_extract.py` asserts that offsets reproduce the excerpt.
- **Completeness check:** `validation.py` raises an error for any concept, relationship or rule with no provenance.
- **Source hash check:** the `sha256` in `model.json` lets an auditor confirm the source file they hold is the one that was processed.
- **Model hash:** `manifest.json` records the model hash, which changes if any fact or provenance changes.

## 7. Limits

- Provenance points to a sentence or definition line, not to a page or section. Page and section locators are deferred (Q8).
- Extractor version is recorded, but the PoC does not keep old extractor code. Rebuilding with a newer version can change results. Comparing the `modelHash` in `manifest.json` between builds shows that something changed, but not what; a model diff tool is a follow-on item.
- Facts produced by a future LLM extractor will need a confidence field in addition to the provenance record. That field is not in the PoC.
