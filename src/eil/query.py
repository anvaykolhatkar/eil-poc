"""Read-only query helpers over a published graph, for the business use cases."""

from __future__ import annotations

import json
from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Any

from .graph import GraphEdge, GraphLoad, GraphNode


@dataclass(frozen=True)
class Neighbor:
    direction: str  # "out" or "in"
    edge: GraphEdge
    node: GraphNode


class GraphView:
    def __init__(self, load: GraphLoad) -> None:
        self._nodes = {n.id: n for n in load.nodes}
        self._out: dict[str, list[GraphEdge]] = defaultdict(list)
        self._in: dict[str, list[GraphEdge]] = defaultdict(list)
        for edge in load.edges:
            self._out[edge.source].append(edge)
            self._in[edge.target].append(edge)

    def node(self, node_id: str) -> GraphNode:
        try:
            return self._nodes[node_id]
        except KeyError:
            raise KeyError(f"no node with id {node_id!r}") from None

    def find_concepts(self, text: str) -> list[GraphNode]:
        needle = text.strip().lower()
        if not needle:
            return []
        matches = [
            n for n in self._nodes.values()
            if n.kind == "Concept" and needle in n.properties["label"].lower()
        ]
        return sorted(matches, key=lambda n: n.id)

    def neighbors(self, node_id: str, predicate: str | None = None) -> list[Neighbor]:
        self.node(node_id)
        result: list[Neighbor] = []
        for edge in self._out.get(node_id, []):
            if predicate is None or edge.predicate == predicate:
                result.append(Neighbor("out", edge, self._nodes[edge.target]))
        for edge in self._in.get(node_id, []):
            if predicate is None or edge.predicate == predicate:
                result.append(Neighbor("in", edge, self._nodes[edge.source]))
        return sorted(result, key=lambda nb: (nb.direction, nb.edge.id))

    def path(self, start: str, end: str) -> list[str] | None:
        """Shortest connection between two nodes, ignoring edge direction."""
        self.node(start)
        self.node(end)
        if start == end:
            return [start]
        parents: dict[str, str | None] = {start: None}
        queue = deque([start])
        while queue:
            current = queue.popleft()
            for edge in self._out.get(current, []) + self._in.get(current, []):
                other = edge.target if edge.source == current else edge.source
                if other in parents:
                    continue
                parents[other] = current
                if other == end:
                    return self._reconstruct(parents, end)
                queue.append(other)
        return None

    @staticmethod
    def _reconstruct(parents: dict[str, str | None], end: str) -> list[str]:
        path = [end]
        while parents[path[-1]] is not None:
            path.append(parents[path[-1]])  # type: ignore[arg-type]
        return list(reversed(path))

    def rules_for(self, concept_id: str) -> list[GraphNode]:
        self.node(concept_id)
        rules = [
            self._nodes[e.source]
            for e in self._in.get(concept_id, [])
            if e.predicate == "APPLIES_TO"
        ]
        return sorted(rules, key=lambda n: n.id)

    def provenance(self, node_id: str) -> list[dict[str, Any]]:
        raw = self.node(node_id).properties.get("provenance", "[]")
        return json.loads(raw)
