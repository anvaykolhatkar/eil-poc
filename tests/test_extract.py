from eil.extract import extract_document
from eil.ingest import ingest_file
from eil.models import UNCLASSIFIED, SourceDocument


def _doc(text: str) -> SourceDocument:
    return SourceDocument(doc_id="doc-test", path="t.md", sha256="0" * 64, text=text)


def test_definition_with_type_becomes_concept(ontology):
    doc = _doc("- **Payment Hub** [Component]: Orchestrates payments.\n")

    result = extract_document(doc, ontology)

    [concept] = result.concepts
    assert concept.id == "payment-hub"
    assert concept.label == "Payment Hub"
    assert concept.concept_type == "Component"
    assert concept.definition == "Orchestrates payments."


def test_definition_without_type_is_unclassified(ontology):
    doc = _doc("- **Event Bus**: Shared messaging backbone.\n")

    [concept] = extract_document(doc, ontology).concepts

    assert concept.concept_type == UNCLASSIFIED


def test_relationship_uses_ontology_verb_map_and_strips_article(ontology):
    doc = _doc("The Payment Hub uses Aurora Ledger.\n")

    [rel] = extract_document(doc, ontology).relationships

    assert rel.source == "payment-hub"
    assert rel.predicate == "USES"
    assert rel.target == "aurora-ledger"
    assert rel.id == "rel:payment-hub:USES:aurora-ledger"


def test_relationship_with_multiword_verb(ontology):
    doc = _doc("Payment Hub publishes to Event Bus.\n")

    [rel] = extract_document(doc, ontology).relationships

    assert rel.predicate == "PUBLISHES_TO"
    assert rel.target == "event-bus"


def test_rule_is_extracted_and_linked_to_mentioned_concepts(ontology):
    doc = _doc(
        "- **Customer Record** [Data Asset]: Personal data.\n\n"
        "Every Customer Record must be encrypted at rest.\n"
    )

    result = extract_document(doc, ontology)

    [rule] = result.rules
    assert rule.applies_to == ["customer-record"]
    assert rule.statement == "Every Customer Record must be encrypted at rest."


def test_sentences_without_normative_marker_are_not_rules(ontology):
    doc = _doc("Access to Customer Record is logged.\n")

    assert extract_document(doc, ontology).rules == []


def test_provenance_offsets_point_back_into_source_text(ontology):
    text = "# Title\n\n- **Payment Hub** [Component]: Orchestrates payments.\n\nPayment Hub uses Aurora Ledger.\n"
    doc = _doc(text)

    result = extract_document(doc, ontology)

    [concept] = result.concepts
    [rel] = result.relationships
    for prov in (concept.provenance[0], rel.provenance[0]):
        assert text[prov.start:prov.end].strip() == prov.excerpt
        assert prov.doc_id == "doc-test"
        assert prov.extractor == "rule-extractor"
        assert prov.extractor_version == "0.1.0"


def test_ingested_file_carries_hash_based_doc_id(tmp_path):
    path = tmp_path / "a.md"
    path.write_text("hello", encoding="utf-8")

    doc = ingest_file(path, tmp_path)

    assert doc.path == "a.md"
    assert doc.doc_id == "doc-" + doc.sha256[:12]
