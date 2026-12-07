"""Core data model for the Enterprise Intelligence Layer (EIL) proof of concept.

Every fact in the model carries provenance: where it was found in a source
document, which extractor produced it, and at which version.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass, field
from typing import Any

UNCLASSIFIED = "Unclassified"


def slugify(text: str) -> str:
    """Return a stable, lowercase identifier for a human-readable label."""
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    if not slug:
        raise ValueError(f"cannot derive an identifier from {text!r}")
    return slug


@dataclass(frozen=True)
class Provenance:
    """Where a fact was found, and what produced it."""

    doc_id: str
    start: int
    end: int
    excerpt: str
    extractor: str
    extractor_version: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Concept:
    id: str
    label: str
    concept_type: str = UNCLASSIFIED
    definition: str = ""
    provenance: list[Provenance] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "label": self.label,
            "type": self.concept_type,
            "definition": self.definition,
            "provenance": [p.to_dict() for p in self.provenance],
        }


@dataclass
class Relationship:
    id: str
    source: str
    predicate: str
    target: str
    provenance: list[Provenance] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "source": self.source,
            "predicate": self.predicate,
            "target": self.target,
            "provenance": [p.to_dict() for p in self.provenance],
        }


@dataclass
class Rule:
    id: str
    statement: str
    applies_to: list[str] = field(default_factory=list)
    provenance: list[Provenance] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "statement": self.statement,
            "applies_to": list(self.applies_to),
            "provenance": [p.to_dict() for p in self.provenance],
        }


@dataclass
class SourceDocument:
    doc_id: str
    path: str
    sha256: str
    text: str


@dataclass
class EnterpriseModel:
    """The governed intelligence model: concepts, relationships and rules."""

    version: str
    concepts: dict[str, Concept] = field(default_factory=dict)
    relationships: dict[str, Relationship] = field(default_factory=dict)
    rules: dict[str, Rule] = field(default_factory=dict)
    sources: dict[str, dict[str, str]] = field(default_factory=dict)
    build_warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "sources": {k: self.sources[k] for k in sorted(self.sources)},
            "concepts": [self.concepts[k].to_dict() for k in sorted(self.concepts)],
            "relationships": [self.relationships[k].to_dict() for k in sorted(self.relationships)],
            "rules": [self.rules[k].to_dict() for k in sorted(self.rules)],
            "build_warnings": list(self.build_warnings),
        }

    def model_hash(self) -> str:
        """Content hash over the whole model, used to prove both targets match."""
        canonical = json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
