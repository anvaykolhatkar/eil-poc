import json

import pytest

from eil.cli import main
from eil.graph import load_graph
from eil.ontology import Ontology
from eil.pipeline import ValidationFailed, run_pipeline
from eil.query import GraphView


def test_end_to_end_build_writes_all_outputs(samples_dir, ontology_path, tmp_path):
    out = tmp_path / "build"

    manifest = run_pipeline(samples_dir, ontology_path, out)

    for name in manifest["outputs"]:
        assert (out / name).is_file(), name
    assert manifest["concepts"] == 10
    assert manifest["relationships"] == 7
    assert manifest["rules"] == 3
    assert manifest["publications"]["palantir_objects"] == manifest["concepts"] + manifest["rules"]


def test_build_output_is_byte_identical_across_runs(samples_dir, ontology_path, tmp_path):
    run_pipeline(samples_dir, ontology_path, tmp_path / "a")
    run_pipeline(samples_dir, ontology_path, tmp_path / "b")

    for name in ("graph.json", "neptune_load.cypher", "palantir_payload.json", "model.json"):
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes(), name


def test_built_graph_answers_use_case_queries(samples_dir, ontology_path, tmp_path):
    run_pipeline(samples_dir, ontology_path, tmp_path)
    view = GraphView(load_graph(tmp_path / "graph.json"))

    assert [n.id for n in view.find_concepts("ledger")] == ["aurora-ledger"]
    assert view.path("onboarding-process", "data-owner") == [
        "onboarding-process", "source-registry", "customer-record", "data-owner",
    ]


def test_validation_failure_blocks_publication_but_writes_report(samples_dir, tmp_path):
    strict = tmp_path / "strict.json"
    strict.write_text(json.dumps({
        "name": "strict", "version": "0.0.1",
        "concept_types": ["Unclassified"],  # deliberately omits Component etc.
        "predicates": ["CONTAINS", "DEPENDS_ON", "FEEDS", "OWNS", "PUBLISHES_TO", "USES"],
        "verb_map": {"uses": "USES"},
    }), encoding="utf-8")
    out = tmp_path / "out"

    with pytest.raises(ValidationFailed):
        run_pipeline(samples_dir, strict, out)

    report = json.loads((out / "validation.json").read_text(encoding="utf-8"))
    assert report["ok"] is False
    assert not (out / "graph.json").exists()


def test_cli_build_and_query(samples_dir, ontology_path, tmp_path, capsys):
    out = tmp_path / "cli-build"

    assert main(["build", "--input", str(samples_dir), "--ontology", str(ontology_path), "--out", str(out)]) == 0
    capsys.readouterr()

    assert main(["query", "--graph", str(out / "graph.json"), "--find", "payment"]) == 0
    assert "payment-hub\tConcept\tPayment Hub" in capsys.readouterr().out

    assert main(["query", "--graph", str(out / "graph.json"), "--path", "partner-gateway", "aurora-ledger"]) == 0
    assert "partner-gateway -> payment-hub -> aurora-ledger" in capsys.readouterr().out


def test_cli_reports_unknown_node_without_traceback(samples_dir, ontology_path, tmp_path, capsys):
    out = tmp_path / "cli-missing"
    main(["build", "--input", str(samples_dir), "--ontology", str(ontology_path), "--out", str(out)])
    capsys.readouterr()

    code = main(["query", "--graph", str(out / "graph.json"), "--neighbors", "nope"])

    assert code == 1
    assert "no node with id 'nope'" in capsys.readouterr().err


def test_cli_build_returns_error_code_on_bad_input(tmp_path, ontology_path, capsys):
    code = main(["build", "--input", str(tmp_path / "missing"), "--ontology", str(ontology_path), "--out", str(tmp_path / "o")])

    assert code == 1
    assert "does not exist" in capsys.readouterr().err
