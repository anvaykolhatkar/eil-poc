"""Merge per-document extractions into one enterprise model.

Merge rules (documented in docs/03-ontology-model.md):
* Concepts are identified by slug of their label; provenance accumulates.
* A concept first seen as an endpoint (Unclassified) takes the type of a later definition.
* Conflicting types keep the first typed value and add a build warning.
* Relationship endpoints with no definition in any source become Unclassified placeholders.
"""

from __future__ import annotations

from collections.abc import Iterable

from .extract import extract_document
from .models import UNCLASSIFIED, Concept, EnterpriseModel, Relationship, Rule, SourceDocument
from .ontology import Ontology


def _merge_concept(model: EnterpriseModel, incoming: Concept) -> None:
    existing = model.concepts.get(incoming.id)
    if existing is None:
        model.concepts[incoming.id] = incoming
        return

    if existing.concept_type == UNCLASSIFIED and incoming.concept_type != UNCLASSIFIED:
        existing.concept_type = incoming.concept_type
    elif incoming.concept_type not in (UNCLASSIFIED, existing.concept_type):
        model.build_warnings.append(
            f"type conflict for {existing.id}: {existing.concept_type!r} vs "
            f"{incoming.concept_type!r}; keeping {existing.concept_type!r}"
        )

    if not existing.definition:
        existing.definition = incoming.definition
    elif incoming.definition and incoming.definition != existing.definition:
        model.build_warnings.append(f"definition conflict for {existing.id}; keeping first")

    existing.provenance.extend(p for p in incoming.provenance if p not in existing.provenance)


def _merge_relationship(model: EnterpriseModel, incoming: Relationship) -> None:
    existing = model.relationships.get(incoming.id)
    if existing is None:
        model.relationships[incoming.id] = incoming
        return
    existing.provenance.extend(p for p in incoming.provenance if p not in existing.provenance)


def _merge_rule(model: EnterpriseModel, incoming: Rule) -> None:
    existing = model.rules.get(incoming.id)
    if existing is None:
        model.rules[incoming.id] = incoming
        return
    existing.applies_to = sorted(set(existing.applies_to) | set(incoming.applies_to))
    existing.provenance.extend(p for p in incoming.provenance if p not in existing.provenance)


def build_model(docs: Iterable[SourceDocument], ontology: Ontology) -> EnterpriseModel:
    model = EnterpriseModel(version=ontology.version)
    for doc in docs:
        model.sources[doc.doc_id] = {"path": doc.path, "sha256": doc.sha256}
        result = extract_document(doc, ontology)

        for concept in result.concepts:
            _merge_concept(model, concept)

        for rel in result.relationships:
            # Every mention of a concept counts as provenance, not only its definition.
            for endpoint in (rel.source, rel.target):
                _merge_concept(
                    model,
                    Concept(
                        id=endpoint,
                        label=result.labels[endpoint],
                        concept_type=UNCLASSIFIED,
                        provenance=list(rel.provenance),
                    ),
                )
            _merge_relationship(model, rel)

        for rule in result.rules:
            _merge_rule(model, rule)

    return model
