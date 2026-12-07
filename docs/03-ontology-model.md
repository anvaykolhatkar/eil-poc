# 03 — Ontology Model

The ontology defines the vocabulary the pipeline accepts. It lives in `ontology/enterprise_model.json` and is versioned with the code.

## 1. Concept types

| Type | Use for | Example |
|---|---|---|
| `Component` | A running system or service | Payment Hub |
| `Data Asset` | Stored or transmitted data | Customer Record |
| `Process` | A sequence of steps | Onboarding Process |
| `Role` | A person or function with accountability | Data Owner |
| `Policy` | A governing statement or standard | (reserved; use rules for statements) |
| `Concept` | A general term or idea | Data Lineage |
| `Unclassified` | Mentioned but never defined. Set automatically. | Event Bus (until defined) |

`Unclassified` is required by the ontology. It is the placeholder type for any concept that appears only as a relationship endpoint.

## 2. Predicates

| Predicate | Verb phrase in source | Meaning |
|---|---|---|
| `DEPENDS_ON` | depends on | A needs B to function |
| `USES` | uses | A calls on or consumes B |
| `PUBLISHES_TO` | publishes to | A sends its output to B |
| `FEEDS` | feeds | A supplies data to B |
| `OWNS` | owns | A is accountable for B |
| `CONTAINS` | contains | A holds B as a member or record |

Reserved predicate, not editable in the ontology: `APPLIES_TO` (Rule → Concept), used for rule links.

## 3. Source conventions

The rule-based extractor recognises three patterns. Source authors should follow them.

**Definition**

```
- **Term** [Type]: One-line definition.
```

The `[Type]` part is optional. Without it the concept is `Unclassified` until another document types it.

**Relationship**

```
Subject verb-phrase Object.
```

Subject and object are capitalised names (one or more capitalised words). Leading `The`, `A` and `An` are dropped. The verb phrase must be one listed in `verb_map`.

**Rule**

```
Any sentence containing the word must or shall.
```

A rule is linked to every known concept whose label appears in the sentence.

## 4. Identity and merging

| Rule | Behaviour |
|---|---|
| Concept identity | `slugify(label)`: lowercase, non-alphanumerics become `-` |
| Repeated definition, same type | Kept once; provenance accumulates |
| Typed later after `Unclassified` | Type updated |
| Conflicting types | First typed value kept; build warning recorded |
| Conflicting definitions | First definition kept; build warning recorded |
| Mentions in relationships | Count as provenance for the concept |
| Relationship identity | `rel:<source>:<PREDICATE>:<target>` |
| Rule identity | `rule-` plus the first 10 hex digits of SHA-1 over the lowercased, whitespace-normalised statement |
| Rule applies-to | Union across documents |

## 5. Validation rules

| Check | Severity |
|---|---|
| Concept type is in `concept_types` | Error |
| Concept has at least one provenance entry | Error |
| Relationship predicate is in `predicates` | Error |
| Relationship endpoints exist as concepts | Error |
| Relationship has provenance | Error |
| Rule has provenance | Error |
| Rule applies to existing concepts only | Error |
| Concept is `Unclassified` (no definition in any source) | Warning |
| Concept has no definition | Warning |
| Rule applies to no known concept | Warning |
| Build-level conflicts | Warning |

## 6. Change control

1. Change `ontology/enterprise_model.json` on a branch.
2. Add or update tests that depend on the change (`tests/test_ontology.py`).
3. Open a merge request. The reviewer checks that the new term has a definition and that the predicate is needed.
4. CI runs the tests and the model build. Any new validation error blocks the merge.
5. Bump `version` in the ontology file. The version is recorded in every output, so consumers can tell which model they received.

## 7. Worked example

Source:

```
- **Customer Record** [Data Asset]: Personal data about a customer.
Data Owner owns Customer Record.
Every Customer Record must be encrypted at rest.
```

Model result:

- Concept `customer-record`, type `Data Asset`, with the definition and two provenance entries.
- Concept `data-owner`, type `Unclassified` until a definition is added.
- Relationship `rel:data-owner:OWNS:customer-record`.
- Rule `rule-<hash>`, applies to `customer-record`.
