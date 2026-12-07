"""Validation of the enterprise model against the ontology.

Errors block publication. Warnings are reported but do not block.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .models import UNCLASSIFIED, EnterpriseModel
from .ontology import Ontology


@dataclass
class ValidationReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict[str, Any]:
        return {"ok": self.ok, "errors": list(self.errors), "warnings": list(self.warnings)}


def validate(model: EnterpriseModel, ontology: Ontology) -> ValidationReport:
    report = ValidationReport()

    for concept in model.concepts.values():
        if concept.concept_type not in ontology.concept_types:
            report.errors.append(f"concept {concept.id}: unknown type {concept.concept_type!r}")
        if not concept.provenance:
            report.errors.append(f"concept {concept.id}: no provenance")
        if concept.concept_type == UNCLASSIFIED:
            report.warnings.append(f"concept {concept.id}: no definition found in any source")
        elif not concept.definition:
            report.warnings.append(f"concept {concept.id}: missing definition")

    for rel in model.relationships.values():
        if rel.predicate not in ontology.predicates:
            report.errors.append(f"relationship {rel.id}: undeclared predicate {rel.predicate!r}")
        for endpoint in (rel.source, rel.target):
            if endpoint not in model.concepts:
                report.errors.append(f"relationship {rel.id}: missing endpoint {endpoint}")
        if not rel.provenance:
            report.errors.append(f"relationship {rel.id}: no provenance")

    for rule in model.rules.values():
        if not rule.provenance:
            report.errors.append(f"rule {rule.id}: no provenance")
        if not rule.applies_to:
            report.warnings.append(f"rule {rule.id}: does not apply to any known concept")
        for cid in rule.applies_to:
            if cid not in model.concepts:
                report.errors.append(f"rule {rule.id}: applies to missing concept {cid}")

    report.warnings.extend(model.build_warnings)
    return report
