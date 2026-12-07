import copy

from eil.models import Relationship
from eil.validation import validate


def test_sample_model_is_valid_with_expected_warnings(sample_model, ontology):
    report = validate(sample_model, ontology)

    assert report.ok, report.errors
    assert any("event-bus" in w for w in report.warnings)


def test_unknown_concept_type_is_an_error(sample_model, ontology):
    model = copy.deepcopy(sample_model)
    model.concepts["payment-hub"].concept_type = "Spaceship"

    report = validate(model, ontology)

    assert not report.ok
    assert any("unknown type 'Spaceship'" in e for e in report.errors)


def test_undeclared_predicate_is_an_error(sample_model, ontology):
    model = copy.deepcopy(sample_model)
    model.relationships["rel:x"] = Relationship(
        id="rel:x", source="payment-hub", predicate="HATES", target="aurora-ledger",
        provenance=sample_model.relationships[next(iter(sample_model.relationships))].provenance,
    )

    report = validate(model, ontology)

    assert any("undeclared predicate 'HATES'" in e for e in report.errors)


def test_missing_provenance_is_an_error(sample_model, ontology):
    model = copy.deepcopy(sample_model)
    model.concepts["payment-hub"].provenance = []

    report = validate(model, ontology)

    assert any("concept payment-hub: no provenance" in e for e in report.errors)


def test_rule_pointing_at_missing_concept_is_an_error(sample_model, ontology):
    model = copy.deepcopy(sample_model)
    rule = next(iter(model.rules.values()))
    rule.applies_to = ["ghost-concept"]

    report = validate(model, ontology)

    assert any("applies to missing concept ghost-concept" in e for e in report.errors)
