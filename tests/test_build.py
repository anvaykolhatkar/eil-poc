from eil.build import build_model
from eil.ingest import ingest_directory
from eil.models import UNCLASSIFIED, SourceDocument


def _doc(doc_id: str, text: str) -> SourceDocument:
    return SourceDocument(doc_id=doc_id, path=f"{doc_id}.md", sha256="0" * 64, text=text)


def test_sample_corpus_builds_expected_counts(sample_model):
    assert len(sample_model.concepts) == 10
    assert len(sample_model.relationships) == 7
    assert len(sample_model.rules) == 3
    assert len(sample_model.sources) == 4


def test_concept_mentioned_in_two_documents_accumulates_provenance(sample_model):
    customer = sample_model.concepts["customer-record"]

    doc_ids = {p.doc_id for p in customer.provenance}
    assert len(doc_ids) >= 2
    assert customer.concept_type == "Data Asset"


def test_undefined_endpoint_becomes_unclassified_placeholder(sample_model):
    event_bus = sample_model.concepts["event-bus"]

    assert event_bus.concept_type == UNCLASSIFIED
    assert event_bus.definition == ""
    assert event_bus.provenance


def test_endpoint_typed_later_takes_definition_type(ontology):
    first = _doc("d1", "Alpha uses Beta.\n")
    second = _doc("d2", "- **Beta** [Component]: The beta service.\n")

    model = build_model([first, second], ontology)

    assert model.concepts["beta"].concept_type == "Component"
    assert model.concepts["beta"].definition == "The beta service."


def test_conflicting_types_are_kept_first_and_reported(ontology):
    first = _doc("d1", "- **Gateway** [Component]: Entry point.\n")
    second = _doc("d2", "- **Gateway** [Process]: Entry flow.\n")

    model = build_model([first, second], ontology)

    assert model.concepts["gateway"].concept_type == "Component"
    assert any("type conflict for gateway" in w for w in model.build_warnings)


def test_build_is_deterministic(ontology, samples_dir):
    a = build_model(ingest_directory(samples_dir), ontology)
    b = build_model(ingest_directory(samples_dir), ontology)

    assert a.model_hash() == b.model_hash()
