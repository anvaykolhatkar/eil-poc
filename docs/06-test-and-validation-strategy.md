# 06 — Test and Validation Strategy

## 1. Test layers

| Layer | What it proves | Where |
|---|---|---|
| Unit | Each function behaves as specified, including edge cases | `tests/test_ingest.py`, `test_ontology.py`, `test_extract.py`, `test_validation.py`, `test_query.py` |
| Model | Merging and validation produce the right model from known inputs | `tests/test_build.py` |
| Publication | Both targets are correct and agree | `tests/test_graph_and_publish.py` |
| End-to-end | The pipeline and CLI produce the expected outputs and answers | `tests/test_pipeline.py` |
| Golden set | The sample corpus yields known counts and facts | Expected values in `test_build.py` and `test_pipeline.py`; source in `samples/` |

## 2. Golden set

The `samples/` folder is the golden set. Its expected output is:

| Item | Count or fact |
|---|---|
| Documents | 4 |
| Concepts | 10 (9 defined, 1 `Unclassified`: `event-bus`) |
| Relationships | 7 |
| Rules | 3 |
| Validation | Passes; 1 warning (`event-bus` unclassified) |
| Cross-document concept | `customer-record` cites two documents |
| Path | `onboarding-process → source-registry → customer-record → data-owner` |

When extraction changes intentionally, update the golden expectations in the same merge request and explain the change in the description. An unexplained change in these counts is a regression.

## 3. Acceptance criteria for the PoC

| # | Criterion | How it is checked |
|---|---|---|
| AC-1 | All tests pass | `pytest` in CI |
| AC-2 | Build of the golden set succeeds with zero validation errors | `eil build` in CI |
| AC-3 | Every fact traces to a source excerpt | Excerpt check and completeness check |
| AC-4 | Two builds of the same input are byte-identical | Determinism test |
| AC-5 | Neptune and Palantir outputs agree | `verify_publications` in the build |
| AC-6 | Use-case queries return expected answers | Query tests |
| AC-7 | Extraction precision and recall meet the agreed thresholds on a labelled set | Deferred until a labelled corpus exists (Q13) |
| AC-8 | Live load into Neptune and Palantir | Deferred (Q6) |

AC-7 and AC-8 are the honest boundary of this PoC. The mechanism is proven offline; the quality and integration numbers need data and environments that have not been provided.

## 4. CI pipeline

Defined in `.gitlab-ci.yml`:

1. **test:** installs the package with test extras, runs pytest, and publishes a JUnit report so GitLab shows failures per test.
2. **build-model:** runs only after tests pass, builds the golden set, and keeps `build/` as an artifact for 30 days.

Recommended additions for the next iteration:

- A schema check on `ontology/enterprise_model.json`.
- A secret and PII scan over the repository.
- A ratchet on extraction quality once the labelled set exists.

## 5. How to run the checks locally

```bash
pip install -e ".[test]"
pytest
eil build --input samples --out build
eil query --graph build/graph.json --find payment
eil query --graph build/graph.json --path partner-gateway aurora-ledger
```

## 6. What to do when a test fails

- **Golden count changed:** check whether the source or the extractor changed. If intended, update the expectation and explain it. If not, treat it as a regression.
- **Determinism test fails:** something depends on time, dictionary order or a path. Fix the source of nondeterminism; do not relax the test.
- **Publication mismatch:** a renderer changed without the other. Fix both or neither.
