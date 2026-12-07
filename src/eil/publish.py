"""Publishers for the two federated targets, both rendered from a GraphLoad.

* render_opencypher: statements for AWS Neptune (openCypher).
* render_palantir_payload: a neutral object/link payload shaped for Palantir Ontology
  ingestion. The exact Palantir API contract is an open question (see docs/05); this
  payload is the internal contract the real loader will adapt.
"""

from __future__ import annotations

import re
from typing import Any

from .graph import GraphLoad

PAYLOAD_FORMAT = "eil-palantir-payload"
PAYLOAD_FORMAT_VERSION = "0.1.0"
_PREDICATE = re.compile(r"^[A-Z][A-Z0-9_]*$")


def _cypher_literal(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace("'", "\\'").replace("\n", "\\n")
    return f"'{escaped}'"


def _assignments(variable: str, props: dict[str, str]) -> str:
    return ", ".join(f"{variable}.{key} = {_cypher_literal(value)}" for key, value in sorted(props.items()))


def render_opencypher(load: GraphLoad) -> list[str]:
    """One idempotent MERGE statement per node and per edge."""
    statements: list[str] = []
    for node in load.nodes:
        props = {**node.properties, "modelVersion": load.model_version}
        statements.append(
            f"MERGE (n:{node.kind} {{id: {_cypher_literal(node.id)}}}) "
            f"SET {_assignments('n', props)}"
        )
    for edge in load.edges:
        if not _PREDICATE.match(edge.predicate):
            raise ValueError(f"predicate {edge.predicate!r} is not a valid relationship type")
        statement = (
            f"MATCH (a {{id: {_cypher_literal(edge.source)}}}), "
            f"(b {{id: {_cypher_literal(edge.target)}}}) "
            f"MERGE (a)-[r:{edge.predicate} {{id: {_cypher_literal(edge.id)}}}]->(b)"
        )
        if edge.properties:
            statement += f" SET {_assignments('r', edge.properties)}"
        statements.append(statement)
    return statements


def render_palantir_payload(load: GraphLoad) -> dict[str, Any]:
    kinds = {n.id: n.kind for n in load.nodes}
    object_types = [
        {"apiName": "Concept", "primaryKey": "id",
         "properties": ["id", "label", "type", "definition", "provenance"]},
        {"apiName": "Rule", "primaryKey": "id",
         "properties": ["id", "statement", "provenance"]},
    ]

    link_types: dict[str, dict[str, str]] = {}
    for edge in load.edges:
        link_types.setdefault(
            edge.predicate,
            {"apiName": edge.predicate,
             "from": kinds[edge.source],
             "to": kinds[edge.target]},
        )

    objects = [
        {
            "objectType": node.kind,
            "primaryKey": node.id,
            "properties": {"id": node.id, **node.properties},
        }
        for node in load.nodes
    ]
    links = [
        {"id": edge.id, "linkType": edge.predicate, "from": edge.source, "to": edge.target}
        for edge in load.edges
    ]

    return {
        "format": PAYLOAD_FORMAT,
        "formatVersion": PAYLOAD_FORMAT_VERSION,
        "modelVersion": load.model_version,
        "modelHash": load.model_hash,
        "objectTypes": object_types,
        "linkTypes": [link_types[k] for k in sorted(link_types)],
        "objects": objects,
        "links": links,
    }


def verify_publications(load: GraphLoad, cypher: list[str], payload: dict[str, Any]) -> list[str]:
    """Check both targets carry the same nodes, edges and model hash."""
    problems: list[str] = []

    node_ids = {n.id for n in load.nodes}
    edge_ids = {e.id for e in load.edges}

    payload_object_ids = {o["primaryKey"] for o in payload["objects"]}
    if payload_object_ids != node_ids:
        problems.append("palantir objects do not match graph nodes")
    payload_link_ids = {l["id"] for l in payload["links"]}
    if payload_link_ids != edge_ids:
        problems.append("palantir links do not match graph edges")
    if payload["modelHash"] != load.model_hash:
        problems.append("palantir payload carries a different model hash")

    node_statements = [s for s in cypher if s.startswith("MERGE (n:")]
    edge_statements = [s for s in cypher if "]->(b)" in s]
    if len(node_statements) != len(node_ids):
        problems.append(
            f"neptune node statements ({len(node_statements)}) != nodes ({len(node_ids)})"
        )
    if len(edge_statements) != len(edge_ids):
        problems.append(
            f"neptune edge statements ({len(edge_statements)}) != edges ({len(edge_ids)})"
        )
    return problems
