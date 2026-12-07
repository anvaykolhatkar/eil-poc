# 05 — Federation and Publishing

The model is published to two platforms. Both come from one intermediate representation, so they cannot disagree about content.

## 1. The neutral intermediate: `GraphLoad`

`graph.py` converts the model into:

- **Nodes:** one per concept (`kind: Concept`) and one per rule (`kind: Rule`). Each has an `id` and string properties.
- **Edges:** one per relationship (its ontology predicate), plus one `APPLIES_TO` edge from each rule to each concept it governs.
- **Header:** `modelVersion` and `modelHash`.

Nodes and edges are sorted by ID, so the output is stable.

## 2. AWS Neptune

### What is produced

`neptune_load.cypher`: one statement per line, each ending in `;`.

Node statement:

```
MERGE (n:Concept {id: 'payment-hub'}) SET n.definition = '...', n.label = 'Payment Hub', n.modelVersion = '0.1.0', n.provenance = '[...]', n.type = 'Component';
```

Edge statement:

```
MATCH (a {id: 'partner-gateway'}), (b {id: 'payment-hub'}) MERGE (a)-[r:DEPENDS_ON {id: 'rel:partner-gateway:DEPENDS_ON:payment-hub'}]->(b);
```

### Why these choices

- **Property graph and openCypher (Q4):** a property graph suits relationship queries and openCypher is the common query language for it. The RDF option stays open for later.
- **`MERGE` everywhere:** re-running the load does not duplicate nodes or edges, so a failed load can be retried.
- **Escaping:** single quotes and backslashes are escaped, and newlines become `\n`. The test suite covers this with a label containing both.
- **Edge predicate validation:** a predicate that is not a valid relationship type (uppercase letters, digits, underscores) is rejected before rendering.

### What is not done

- The PoC does not connect to a cluster. A loader (Neptune bulk loader, or a script that runs the statements) is outside this code. For a large model the bulk loader from S3 is the usual route; the statement form is suitable for small loads and for review.
- The Neptune endpoint, IAM authentication and VPC access are the platform team's concern.

## 3. Palantir

### What is produced

`palantir_payload.json`, with:

| Section | Content |
|---|---|
| `format`, `formatVersion` | Identifies the payload contract |
| `modelVersion`, `modelHash` | Ties the payload to one model |
| `objectTypes` | `Concept` and `Rule`, each with a primary key and property list |
| `linkTypes` | One per predicate, with the kinds at each end (for example `APPLIES_TO`: Rule → Concept) |
| `objects` | One per node, keyed by `primaryKey` |
| `links` | One per edge, with `linkType`, `from`, `to` and a stable `id` |

### Why this shape

Palantir's Ontology models data as objects and links, which maps directly from concepts and relationships. The payload is a neutral description of that mapping.

### What is not done (Q5)

The real Palantir ingestion contract is not confirmed. Before the live push, the team must check:

- Object type and link type naming rules, and whether the names above are accepted as they are.
- The ingestion mechanism: API, dataset-backed pipeline, or other.
- How object and link primary keys are set and whether they must be unique across types.
- How to represent provenance: as a property (as here) or as linked provenance objects.

The adapter that converts `palantir_payload.json` into the real calls is the only code that should change when the contract is confirmed.

## 4. Cross-target verification

`verify_publications` runs before anything is written to the output folder, and the build fails if any check fails:

| Check | Meaning |
|---|---|
| Palantir objects = graph nodes | Same identifiers on both sides |
| Palantir links = graph edges | Same edge identifiers |
| Palantir `modelHash` = graph hash | Same model |
| Neptune node statements = nodes | One statement per node |
| Neptune edge statements = edges | One statement per edge |

Tests `test_verification_detects_a_dropped_neptune_statement` and `test_verification_detects_a_stale_palantir_payload` confirm that the check fails when a publication is wrong.

## 5. Governance of publication

- Publication happens only from a model that passed validation.
- The `manifest.json` records counts and the model hash for every published build, which gives the audit trail.
- Re-publishing an unchanged model should produce the same hash; the determinism test checks this.

## 6. Open items before live publication

1. Confirm the Palantir payload contract and naming (Q5).
2. Obtain a Neptune test cluster, and run the load in a non-production account (Q6).
3. Agree which service account and credentials CI may use, stored as CI secrets and never in the repository (NFR-5).
4. Define the rollback procedure: rebuild from the previous commit and re-run the load with `MERGE`; removing stale nodes needs a separate, reviewed step.
