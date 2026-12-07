import pytest

from eil.graph import to_graph_load
from eil.query import GraphView


@pytest.fixture
def view(sample_model):
    return GraphView(to_graph_load(sample_model))


def test_find_concepts_is_case_insensitive_substring(view):
    ids = [n.id for n in view.find_concepts("PAYMENT")]

    assert ids == ["payment-hub"]


def test_find_concepts_with_blank_text_returns_nothing(view):
    assert view.find_concepts("   ") == []


def test_neighbors_show_both_directions(view):
    neighbors = view.neighbors("payment-hub")
    summary = {(nb.direction, nb.edge.predicate, nb.node.id) for nb in neighbors}

    assert ("out", "USES", "aurora-ledger") in summary
    assert ("out", "PUBLISHES_TO", "event-bus") in summary
    assert ("in", "DEPENDS_ON", "partner-gateway") in summary


def test_neighbors_can_filter_by_predicate(view):
    neighbors = view.neighbors("payment-hub", predicate="USES")

    assert [nb.node.id for nb in neighbors] == ["aurora-ledger"]


def test_shortest_path_crosses_two_hops(view):
    path = view.path("partner-gateway", "aurora-ledger")

    assert path == ["partner-gateway", "payment-hub", "aurora-ledger"]


def test_path_is_none_for_isolated_concept(view):
    assert view.path("data-lineage", "payment-hub") is None


def test_path_to_self_is_trivial(view):
    assert view.path("payment-hub", "payment-hub") == ["payment-hub"]


def test_rules_for_concept_across_documents(view):
    statements = sorted(r.properties["statement"] for r in view.rules_for("customer-record"))

    assert statements == [
        "Access to Customer Record shall be logged.",
        "Every Customer Record must be encrypted at rest.",
    ]


def test_provenance_points_to_source_documents(view):
    prov = view.provenance("customer-record")

    assert prov
    assert all(p["extractor"] == "rule-extractor" for p in prov)


def test_unknown_node_raises_key_error(view):
    with pytest.raises(KeyError):
        view.neighbors("no-such-node")
