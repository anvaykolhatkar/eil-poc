# Enterprise Intelligence Layer (EIL) — Proof of Concept

This repository contains an initial implementation of the EIL proof of concept: a pipeline that turns enterprise documents into a governed model of concepts, relationships and rules, with provenance back to every source excerpt, published to AWS Neptune and Palantir.

Start with the requirements analysis, which lists the open questions and the default choice the code currently makes for each:

- [docs/01-requirements-analysis.md](docs/01-requirements-analysis.md)
- [docs/02-architecture.md](docs/02-architecture.md)
- [docs/03-ontology-model.md](docs/03-ontology-model.md)
- [docs/04-provenance-and-traceability.md](docs/04-provenance-and-traceability.md)
- [docs/05-federation-and-publishing.md](docs/05-federation-and-publishing.md)
- [docs/06-test-and-validation-strategy.md](docs/06-test-and-validation-strategy.md)

## Layout

```
ontology/enterprise_model.json   ontology as code (types, predicates, verb map)
samples/                         synthetic golden-set documents
src/eil/                         pipeline package
tests/                           automated tests
docs/                            requirements, architecture, design and test docs
.gitlab-ci.yml                   test and build stages
```

## Quick start

Requires Python 3.11 or later.

```bash
pip install -e ".[test]"
pytest
eil build --input samples --out build
eil query --graph build/graph.json --find payment
eil query --graph build/graph.json --neighbors payment-hub
eil query --graph build/graph.json --path partner-gateway aurora-ledger
eil query --graph build/graph.json --rules customer-record
eil query --graph build/graph.json --provenance customer-record
```

Without installing, use `PYTHONPATH=src python -m eil ...`.

## Build outputs

`eil build` writes to the output directory:

| File | Purpose |
|---|---|
| `model.json` | Full model with provenance |
| `graph.json` | Neutral graph load, used by queries |
| `neptune_load.cypher` | openCypher statements for Neptune |
| `palantir_payload.json` | Object and link payload for Palantir |
| `validation.json` | Validation errors and warnings |
| `manifest.json` | Counts, model hash, output list |

The build stops, without publishing, if validation reports an error or if the two publications disagree.

## Status

Implemented: ingestion, rule-based extraction with provenance, model merging, ontology validation, neutral graph load, Neptune and Palantir rendering with cross-target verification, query helpers, CLI, tests, CI definition.

Not yet implemented (see docs/01, Q5, Q6, Q13): live loading into Neptune, the Palantir ingestion adapter, labelled-set quality measurement, PDF and Office ingestion, incremental builds, synonym handling.
