import copy
import json

from eil.graph import GraphLoad, GraphNode, load_graph, to_graph_load
from eil.publish import render_opencypher, render_palantir_payload, verify_publications


def test_graph_load_has_one_node_per_concept_and_rule(sample_model):
    load = to_graph_load(sample_model)

    kinds = [n.kind for n in load.nodes]
    assert kinds.count("Concept") == len(sample_model.concepts)
    assert kinds.count("Rule") == len(sample_model.rules)


def test_rule_links_become_applies_to_edges(sample_model):
    load = to_graph_load(sample_model)

    applies = [e for e in load.edges if e.predicate == "APPLIES_TO"]
    expected = sum(len(r.applies_to) for r in sample_model.rules.values())
    assert len(applies) == expected


def test_graph_load_round_trips_through_json(sample_model, tmp_path):
    load = to_graph_load(sample_model)
    path = tmp_path / "graph.json"
    path.write_text(json.dumps(load.to_dict()), encoding="utf-8")

    assert load_graph(path).to_dict() == load.to_dict()


def test_opencypher_has_one_statement_per_node_and_edge(sample_model):
    load = to_graph_load(sample_model)

    statements = render_opencypher(load)

    nodes = [s for s in statements if s.startswith("MERGE (n:")]
    edges = [s for s in statements if "]->(b)" in s]
    assert len(nodes) == len(load.nodes)
    assert len(edges) == len(load.edges)


def test_opencypher_escapes_quotes_and_backslashes():
    load = GraphLoad(
        model_version="0.1.0",
        model_hash="h",
        nodes=[GraphNode("bobs", "Concept", {"label": "Bob's \\ Service", "type": "Component",
                                             "definition": "line1\nline2", "provenance": "[]"})],
        edges=[],
    )

    [statement] = render_opencypher(load)

    assert "Bob\\'s \\\\ Service" in statement
    assert "line1\\nline2" in statement


def test_palantir_payload_matches_graph_exactly(sample_model):
    load = to_graph_load(sample_model)

    payload = render_palantir_payload(load)

    assert payload["format"] == "eil-palantir-payload"
    assert payload["modelHash"] == load.model_hash
    assert {o["primaryKey"] for o in payload["objects"]} == {n.id for n in load.nodes}
    assert {l["id"] for l in payload["links"]} == {e.id for e in load.edges}


def test_link_types_record_endpoint_kinds(sample_model):
    payload = render_palantir_payload(to_graph_load(sample_model))

    by_name = {lt["apiName"]: lt for lt in payload["linkTypes"]}
    assert by_name["APPLIES_TO"] == {"apiName": "APPLIES_TO", "from": "Rule", "to": "Concept"}
    assert by_name["DEPENDS_ON"] == {"apiName": "DEPENDS_ON", "from": "Concept", "to": "Concept"}


def test_both_targets_verify_clean(sample_model):
    load = to_graph_load(sample_model)

    problems = verify_publications(load, render_opencypher(load), render_palantir_payload(load))

    assert problems == []


def test_verification_detects_a_dropped_neptune_statement(sample_model):
    load = to_graph_load(sample_model)
    cypher = render_opencypher(load)[:-1]

    problems = verify_publications(load, cypher, render_palantir_payload(load))

    assert any("edge statements" in p for p in problems)


def test_verification_detects_a_stale_palantir_payload(sample_model):
    load = to_graph_load(sample_model)
    payload = copy.deepcopy(render_palantir_payload(load))
    payload["objects"].pop()

    problems = verify_publications(load, render_opencypher(load), payload)

    assert "palantir objects do not match graph nodes" in problems
