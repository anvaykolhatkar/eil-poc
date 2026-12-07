"""Neutral graph-load representation: the single source for every published target.

Neptune and Palantir renderers both read from GraphLoad, so they cannot drift
apart from one another. Property values are strings so that every target can
store them without schema guesswork; structured values are JSON-encoded.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .models import EnterpriseModel

RESERVED_PREDICATES = frozenset({"APPLIES_TO"})


@dataclass(frozen=True)
class GraphNode:
    id: str
    kind: str  # "Concept" or "Rule"
    properties: dict[str, str]


@dataclass(frozen=True)
class GraphEdge:
    id: str
    predicate: str
    source: str
    target: str
    properties: dict[str, str] = field(default_factory=dict)


@dataclass
class GraphLoad:
    model_version: str
    model_hash: str
    nodes: list[GraphNode]
    edges: list[GraphEdge]

    def to_dict(self) -> dict[str, Any]:
        return {
            "modelVersion": self.model_version,
            "modelHash": self.model_hash,
            "nodes": [
                {"id": n.id, "kind": n.kind, "properties": n.properties} for n in self.nodes
            ],
            "edges": [
                {
                    "id": e.id,
                    "predicate": e.predicate,
                    "source": e.source,
                    "target": e.target,
                    "properties": e.properties,
                }
                for e in self.edges
            ],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "GraphLoad":
        return cls(
            model_version=data["modelVersion"],
            model_hash=data["modelHash"],
            nodes=[GraphNode(n["id"], n["kind"], dict(n["properties"])) for n in data["nodes"]],
            edges=[
                GraphEdge(e["id"], e["predicate"], e["source"], e["target"], dict(e["properties"]))
                for e in data["edges"]
            ],
        )


def to_graph_load(model: EnterpriseModel) -> GraphLoad:
    nodes: list[GraphNode] = []
    edges: list[GraphEdge] = []

    for cid in sorted(model.concepts):
        c = model.concepts[cid]
        nodes.append(
            GraphNode(
                id=c.id,
                kind="Concept",
                properties={
                    "label": c.label,
                    "type": c.concept_type,
                    "definition": c.definition,
                    "provenance": json.dumps([p.to_dict() for p in c.provenance], sort_keys=True),
                },
            )
        )

    for rid in sorted(model.rules):
        r = model.rules[rid]
        nodes.append(
            GraphNode(
                id=r.id,
                kind="Rule",
                properties={
                    "statement": r.statement,
                    "provenance": json.dumps([p.to_dict() for p in r.provenance], sort_keys=True),
                },
            )
        )
        for cid in r.applies_to:
            edges.append(
                GraphEdge(
                    id=f"{r.id}:APPLIES_TO:{cid}",
                    predicate="APPLIES_TO",
                    source=r.id,
                    target=cid,
                )
            )

    for rel_id in sorted(model.relationships):
        rel = model.relationships[rel_id]
        edges.append(
            GraphEdge(
                id=rel.id,
                predicate=rel.predicate,
                source=rel.source,
                target=rel.target,
                properties={
                    "provenance": json.dumps([p.to_dict() for p in rel.provenance], sort_keys=True)
                },
            )
        )

    return GraphLoad(
        model_version=model.version,
        model_hash=model.model_hash(),
        nodes=nodes,
        edges=sorted(edges, key=lambda e: e.id),
    )


def load_graph(path: Path | str) -> GraphLoad:
    return GraphLoad.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))
