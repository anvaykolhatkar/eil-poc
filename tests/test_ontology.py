import json

import pytest

from eil.models import UNCLASSIFIED
from eil.ontology import Ontology


def test_shipped_ontology_loads(ontology):
    assert ontology.name == "eil-core"
    assert UNCLASSIFIED in ontology.concept_types
    assert ontology.verb_map["depends on"] == "DEPENDS_ON"
    assert set(ontology.verb_map.values()) <= ontology.predicates


def _write(tmp_path, data):
    path = tmp_path / "onto.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


BASE = {
    "name": "t",
    "version": "1",
    "concept_types": ["Component", "Unclassified"],
    "predicates": ["USES"],
    "verb_map": {"uses": "USES"},
}


def test_verb_mapping_to_undeclared_predicate_is_rejected(tmp_path):
    data = {**BASE, "verb_map": {"uses": "USES", "owns": "OWNS"}}
    with pytest.raises(ValueError, match="undeclared predicate"):
        Ontology.load(_write(tmp_path, data))


def test_ontology_must_declare_unclassified(tmp_path):
    data = {**BASE, "concept_types": ["Component"]}
    with pytest.raises(ValueError, match="Unclassified"):
        Ontology.load(_write(tmp_path, data))
