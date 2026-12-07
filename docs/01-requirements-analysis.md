# 01 — Requirements Analysis

**Project:** Enterprise Intelligence Layer (EIL) Proof of Concept
**Target completion:** March 31, 2027
**Status:** Draft for review. Default choices are marked so they can be overruled.

---

## 1. Problem statement

Enterprise knowledge lives in documents: architecture notes, policies, process descriptions, and data definitions. It is hard to find, hard to trace back to its source, and inconsistent when different teams describe the same thing. The EIL proof of concept must turn those documents into a governed, queryable model of concepts, relationships and rules, and publish that one model to two consumers: AWS Neptune (graph queries) and Palantir (operational use).

## 2. Scope

### In scope for the PoC

| Area | Included |
|---|---|
| Ingestion | Markdown and plain-text documents from a local directory |
| Extraction | Concepts (definitions), relationships (verb-based), rules (`must`/`shall` statements) |
| Model | Concepts, relationships, rules, provenance, versioning, content hash |
| Governance | Ontology held as code; validation gate; model hash |
| Publication | Neptune openCypher load file; Palantir-shaped JSON payload; cross-target consistency check |
| Use cases | Concept lookup, neighbours, path between concepts, rules for a concept, provenance lookup |
| Engineering | Python package, CLI, automated tests, GitLab CI definition |

### Out of scope for the PoC

- Live loading into a running Neptune cluster or Palantir stack (requires environments and credentials we have not been given; see Q6).
- LLM-based extraction in production form. An extractor interface is defined so one can be added.
- PDF, Word, slides, and spreadsheet ingestion. Documents are converted upstream to Markdown or text.
- Incremental re-processing, entity resolution across synonyms, and multi-language sources.
- Access control and row-level security beyond what the target platforms provide.

## 3. Objectives mapped to requirements

### Objective 1 — Enterprise Knowledge Harvesting

| ID | Requirement | Acceptance criterion |
|---|---|---|
| FR-1.1 | Ingest all supported files under an input directory | Every `.md`/`.txt` file appears once in the output, in stable order |
| FR-1.2 | Extract concepts, relationships and rules from each document | Sample corpus yields the expected 10 concepts, 7 relationships, 3 rules |
| FR-1.3 | Every extracted fact carries provenance (document, character span, excerpt, extractor, version) | `text[start:end]` equals the stored excerpt for every fact |
| FR-1.4 | Facts mentioned in several documents accumulate provenance | `customer-record` cites at least two documents |
| FR-1.5 | Ingestion is deterministic | Two builds of the same input produce byte-identical outputs |

### Objective 2 — Enterprise Ontology and Knowledge Modeling

| ID | Requirement | Acceptance criterion |
|---|---|---|
| FR-2.1 | Concepts have a type from a controlled vocabulary | Unknown types fail validation |
| FR-2.2 | Relationship predicates come from a controlled vocabulary | Undeclared predicates fail validation |
| FR-2.3 | The ontology is versioned in the repository as code | `ontology/enterprise_model.json` is the single definition; the version is recorded in every output |
| FR-2.4 | Concepts have semantic definitions where the source gives one | Concepts without a definition raise a warning, not an error |
| FR-2.5 | Validation gates publication | An invalid model writes `validation.json` and publishes nothing |

### Objective 3 — Knowledge Graph and Platform Federation

| ID | Requirement | Acceptance criterion |
|---|---|---|
| FR-3.1 | Publish to AWS Neptune | A loadable openCypher file, one idempotent statement per node and edge |
| FR-3.2 | Publish to Palantir | A payload of object types, link types, objects and links |
| FR-3.3 | Both targets come from one intermediate representation | Neither renderer reads the model directly |
| FR-3.4 | The two publications are verified against each other | Same node IDs, edge IDs, counts and model hash, or the build fails |

### Objective 4 — Business Use-Case Integration

| ID | Requirement | Acceptance criterion |
|---|---|---|
| FR-4.1 | Find concepts by name | `find` returns matches case-insensitively |
| FR-4.2 | Show relationships of a concept | `neighbors` returns both directions, optionally filtered by predicate |
| FR-4.3 | Explain how two concepts are connected | `path` returns the shortest connection, or none |
| FR-4.4 | List rules that govern a concept | `rules_for` spans documents |
| FR-4.5 | Show where a fact came from | `provenance` returns the source excerpts |

### Objective 5 — Engineering Quality and Validation

| ID | Requirement | Acceptance criterion |
|---|---|---|
| FR-5.1 | Automated tests for every pipeline stage | Test suite covers ingest, extract, build, validate, graph, publish, query, CLI |
| FR-5.2 | Automated build in CI | `.gitlab-ci.yml` runs tests, then builds the model and keeps artifacts |
| FR-5.3 | Extraction regression detection | Golden-set expectations in tests fail when extraction changes unexpectedly |
| FR-5.4 | Provenance completeness check | Validation errors on any fact with no provenance |

## 4. Non-functional requirements

| ID | Category | Requirement | Default target |
|---|---|---|---|
| NFR-1 | Traceability | Every output traces to a source excerpt | 100% of facts |
| NFR-2 | Reproducibility | Same input and ontology version give same output | Byte-identical |
| NFR-3 | Governance | Changes to the ontology go through review | GitLab merge request |
| NFR-4 | Portability | Runs without cloud access | Python 3.11+, standard library only at runtime |
| NFR-5 | Security | No credentials or real enterprise data in the repository | Synthetic samples only |
| NFR-6 | Performance | Build completes on a laptop for a corpus of this size | Under 5 seconds for the sample set; a larger target is an open question (Q13) |
| NFR-7 | Extraction quality | Precision and recall measured on a labelled set | Proposed: at least 0.90 precision on the golden set (Q13) |

## 5. Assumptions

- A1. Source documents are or can be converted to Markdown or plain text.
- A2. Sources use a consistent convention for defining terms (bold name, optional type, colon, definition). Documents that do not follow it will yield fewer concepts. This is the main limit of the rule-based approach.
- A3. Concept identity is by exact label (after slugging). Synonyms are not merged in the PoC.
- A4. Neptune and Palantir are reachable later by the team that owns them; the PoC supplies loader inputs, not a deployed integration.
- A5. The team uses GitLab and can run Python 3.11+ in CI.

## 6. Open questions and default choices

Each question lists the default the PoC already implements. If you have no preference, the default stands.

| # | Question | Why it matters | Default choice (implemented) |
|---|---|---|---|
| Q1 | Which document formats must be supported in the PoC? | Drives ingestion effort | Markdown and plain text. Other formats are converted upstream. |
| Q2 | Should extraction be rule-based, LLM-based, or both? | Accuracy, cost, auditability | Deterministic rule-based extractor. The output format is the same for any future extractor, so an LLM extractor can be added behind the same interface. |
| Q3 | How is the ontology represented? | Tooling and interoperability | JSON file validated by Python. OWL and SHACL are deferred until a consumer needs them. |
| Q4 | Which graph model does Neptune use: property graph or RDF? | Query language and load format | Property graph, loaded as openCypher. RDF/SPARQL is deferred. |
| Q5 | How does data reach Palantir? | Integration design and access | The PoC produces a neutral payload shaped for Palantir Ontology ingestion. The real push (API or pipeline) is written once access and the object-type naming rules are confirmed. |
| Q6 | Will we have a Neptune cluster and a Palantir environment during the PoC? | Whether loading can be proven end to end | Not assumed. Offline validation of loader inputs is the PoC exit criterion; a live load is a follow-on task. |
| Q7 | Who approves ontology changes? | Governance and speed | One reviewer from the architecture group, via GitLab merge request. |
| Q8 | How granular must provenance be? | Storage size and trust | Document ID (content hash), character offsets, excerpt, extractor name and version. Page-level or paragraph-level locators are deferred. |
| Q9 | What runtime and language? | Team skills and CI image | Python 3.11+, standard library at runtime, pytest for tests. |
| Q10 | How are concepts identified across documents? | Duplicates versus over-merging | Slug of the label. Exact match only. Synonym handling is a later entity-resolution step. |
| Q11 | How are changed or removed documents handled? | Staleness of the graph | Each build is a full rebuild. Document IDs are content hashes, so an edited document gets a new ID and its old facts disappear on rebuild. |
| Q12 | Which concept types and predicates are needed beyond the PoC set? | Ontology scope | Start with 7 concept types and 6 predicates (see `docs/03-ontology-model.md`). Extend through merge requests. |
| Q13 | What are the acceptance thresholds for extraction quality and corpus size? | Definition of done | Proposed: at least 0.90 precision and 0.80 recall on a labelled golden set, and a corpus of at least 100 documents. The PoC proves the mechanism, not these numbers. |
| Q14 | Is the data sensitive? | Storage and sharing rules | Treat all inputs as confidential. Only synthetic samples are committed. |
| Q15 | Which use cases are the priority for the demonstration? | Scope of objective 4 | Three: finding the rules that govern a data asset; tracing how a component depends on a data asset; showing where a fact came from. |

## 7. Risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Source documents do not follow the definition convention, so extraction is thin | High | High | Publish an authoring guide for source documents; add extractor rules as patterns are found |
| Label-based identity creates false duplicates or misses synonyms | Medium | Medium | Golden-set tests; entity resolution is a planned follow-on |
| Neptune and Palantir models drift apart | Medium | High | Single intermediate representation plus the cross-target verification step |
| Palantir payload shape differs from the real API | High | Medium | Isolate it in `publish.py`; confirm against the API before the live push |
| Live environments are not available in time | Medium | High | Offline loader validation is the PoC exit criterion (Q6) |
| Sensitive content committed by mistake | Low | High | Synthetic samples only; add a secret and PII scan to CI in the next iteration |
