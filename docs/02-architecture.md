# 02 — Architecture

## 1. Overview

The PoC is a batch pipeline. Each run reads a directory of source documents, builds a governed model, checks it, and writes a set of outputs. The model has one source of truth and two publications.

```
 samples/ (Markdown, text)
        │
        ▼
 ┌─────────────┐   content hash   ┌──────────────┐
 │  ingest.py  │ ───────────────▶ │ SourceDocument│
 └─────────────┘                  └──────┬───────┘
                                         │
 ontology/enterprise_model.json          ▼
        │                        ┌──────────────┐
        └──────────────────────▶ │ extract.py   │  concepts, relationships,
                                 │ (rule-based) │  rules + character provenance
                                 └──────┬───────┘
                                        ▼
                                 ┌──────────────┐
                                 │  build.py    │  merge, placeholders, warnings
                                 └──────┬───────┘
                                        ▼
                                 ┌──────────────┐        validation.json
                                 │ EnterpriseModel│ ──▶  (errors block publish)
                                 │  + model hash│
                                 └──────┬───────┘
                                        ▼
                                 ┌──────────────┐
                                 │  graph.py    │  GraphLoad: neutral intermediate
                                 └──┬───────┬───┘
                                    ▼       ▼
                    ┌─────────────────┐  ┌────────────────────┐
                    │ publish.py      │  │ publish.py         │
                    │ openCypher      │  │ Palantir payload   │
                    │ (Neptune)       │  │                    │
                    └───────┬─────────┘  └──────────┬─────────┘
                            ▼                       ▼
                  neptune_load.cypher     palantir_payload.json
                            └──── verify_publications ────┘
                                        │
                                        ▼
                                  manifest.json
```

Query helpers (`query.py`) read `graph.json`, so business queries run on the same artifact that is published.

## 2. Components

| Module | Responsibility | Key types |
|---|---|---|
| `ingest.py` | Read supported files; assign content-hash document IDs; reject duplicate content | `SourceDocument` |
| `ontology.py` | Load and self-check the ontology (concept types, predicates, verb map) | `Ontology` |
| `extract.py` | Rule-based extraction of definitions, relationships and rules, with provenance | `ExtractionResult` |
| `build.py` | Merge per-document results into one model; create placeholders; record conflicts | `build_model` |
| `models.py` | Core entities and the model hash | `Concept`, `Relationship`, `Rule`, `Provenance`, `EnterpriseModel` |
| `validation.py` | Errors (block publication) and warnings (report only) | `ValidationReport` |
| `graph.py` | Neutral graph-load representation used by every publisher | `GraphLoad`, `GraphNode`, `GraphEdge` |
| `publish.py` | Render openCypher and the Palantir payload; verify they agree | `render_opencypher`, `render_palantir_payload`, `verify_publications` |
| `query.py` | Read-only graph queries for the use cases | `GraphView` |
| `pipeline.py` | Orchestrate a full build and write the outputs | `run_pipeline` |
| `cli.py` | `eil build` and `eil query` | `main` |

## 3. Data flow contracts

### 3.1 Inputs

- **Source directory:** `.md` and `.txt` files, UTF-8, any depth.
- **Ontology:** `ontology/enterprise_model.json`. Its `version` is stamped on every output.

### 3.2 Outputs of `eil build`

| File | Purpose | Consumer |
|---|---|---|
| `model.json` | Full model with provenance | Audit, review, future tooling |
| `graph.json` | Neutral graph load | Query helpers; reference for other targets |
| `neptune_load.cypher` | One statement per node and edge, ending in `;` | Neptune loader job |
| `palantir_payload.json` | Object types, link types, objects, links | Palantir ingestion adapter |
| `validation.json` | Errors and warnings | CI gate, reviewers |
| `manifest.json` | Counts, model hash, output list | CI artifact, release record |

### 3.3 Graph schema

- **Node kinds:** `Concept` (properties: `label`, `type`, `definition`, `provenance`) and `Rule` (properties: `statement`, `provenance`).
- **Edge predicates:** the ontology predicates (`CONTAINS`, `DEPENDS_ON`, `FEEDS`, `OWNS`, `PUBLISHES_TO`, `USES`) plus the reserved `APPLIES_TO` (Rule → Concept).
- **Identifiers:** concept IDs are slugs of the label (`payment-hub`). Rule IDs are `rule-` plus a hash of the normalised statement. Edge IDs are `rel:<source>:<PREDICATE>:<target>` or `<rule>:APPLIES_TO:<concept>`.
- **Structured values** (`provenance`) are stored as JSON strings so every target can store them.

## 4. Key design decisions

| # | Decision | Rationale | Alternatives considered |
|---|---|---|---|
| ADR-1 | Batch pipeline with full rebuilds | Simple to reason about and reproduce; fits the PoC | Incremental indexing (deferred; Q11) |
| ADR-2 | Rule-based extraction behind a stable output shape | Deterministic, testable, explainable, no cloud dependency | LLM extraction (addable later; Q2) |
| ADR-3 | Ontology as a versioned JSON file, checked by code | Reviewable in merge requests; no extra tooling | OWL/SHACL (deferred; Q3) |
| ADR-4 | Content-hash document IDs | Stable, reproducible, detects edits | Path-based IDs (break on rename; hide edits) |
| ADR-5 | Neutral `GraphLoad` between model and publishers | One place for truth; publishers cannot drift | Each publisher reads the model directly |
| ADR-6 | Cross-target verification fails the build | Makes divergence visible at build time | Trust the renderers |
| ADR-7 | Standard library at runtime | Fewest dependencies in a regulated environment | Frameworks (not needed for the PoC) |
| ADR-8 | Validation errors block publication, warnings do not | Keeps gaps visible without stopping useful builds | Everything blocks (too brittle for sparse sources) |

## 5. Deployment view

- **Repository:** GitLab, with `ontology/` and `samples/` under review.
- **CI:** the `test` stage runs pytest; the `build-model` stage runs `eil build` and keeps `build/` as an artifact (see `.gitlab-ci.yml`).
- **Neptune:** a loader job (outside the PoC code) runs the statements in `neptune_load.cypher` against the target cluster. The PoC does not connect to Neptune.
- **Palantir:** an adapter (outside the PoC code) reads `palantir_payload.json` and calls the Palantir ingestion interface once its contract is confirmed (Q5).

## 6. Extension points

- **Extractor:** add a module that returns `ExtractionResult`; `build_model` accepts its output unchanged.
- **Publisher:** add a renderer that reads `GraphLoad` and extend `verify_publications` to cover it.
- **Concept types and predicates:** change `ontology/enterprise_model.json`; no code change needed for new types, although verb mappings also live there.
- **Query:** add methods to `GraphView`; the use-case list is in `01-requirements-analysis.md`.

## 7. Known limits of the PoC

- Concept identity is by exact label. "Payment Hub" and "payment hub gateway" are different concepts.
- Substring label matching for rules can over-attach: a concept named `Data` would match every sentence containing "data".
- Sentence-level rule detection depends on `must` or `shall`. Policies using "is required to" are missed.
- Only the first typed definition wins; later conflicts are reported as build warnings.
