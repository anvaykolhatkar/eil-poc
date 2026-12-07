"""The enterprise ontology definition, held as code (JSON) and loaded here."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .models import UNCLASSIFIED


@dataclass
class Ontology:
    name: str
    version: str
    concept_types: frozenset[str]
    predicates: frozenset[str]
    verb_map: dict[str, str]

    @classmethod
    def load(cls, path: Path | str) -> "Ontology":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        ontology = cls(
            name=data["name"],
            version=data["version"],
            concept_types=frozenset(data["concept_types"]),
            predicates=frozenset(data["predicates"]),
            verb_map=dict(data["verb_map"]),
        )
        ontology._check_self_consistent()
        return ontology

    def _check_self_consistent(self) -> None:
        if UNCLASSIFIED not in self.concept_types:
            raise ValueError(f"ontology must declare the {UNCLASSIFIED!r} concept type")
        for verb, predicate in self.verb_map.items():
            if predicate not in self.predicates:
                raise ValueError(
                    f"verb {verb!r} maps to undeclared predicate {predicate!r}"
                )
