"""End-to-end build: ingest -> extract -> validate -> publish, with a manifest."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .build import build_model
from .graph import to_graph_load
from .ingest import ingest_directory
from .ontology import Ontology
from .publish import render_opencypher, render_palantir_payload, verify_publications
from .validation import validate


class ValidationFailed(RuntimeError):
    pass


class PublicationMismatch(RuntimeError):
    pass


def run_pipeline(input_dir: Path | str, ontology_path: Path | str, out_dir: Path | str) -> dict[str, Any]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    docs = ingest_directory(Path(input_dir))
    ontology = Ontology.load(ontology_path)
    model = build_model(docs, ontology)
    report = validate(model, ontology)
    (out / "validation.json").write_text(json.dumps(report.to_dict(), indent=2) + "\n", encoding="utf-8")
    if not report.ok:
        raise ValidationFailed("; ".join(report.errors))

    load = to_graph_load(model)
    cypher = render_opencypher(load)
    payload = render_palantir_payload(load)
    problems = verify_publications(load, cypher, payload)
    if problems:
        raise PublicationMismatch("; ".join(problems))

    (out / "model.json").write_text(json.dumps(model.to_dict(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (out / "graph.json").write_text(json.dumps(load.to_dict(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (out / "neptune_load.cypher").write_text("\n".join(s + ";" for s in cypher) + "\n", encoding="utf-8")
    (out / "palantir_payload.json").write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    manifest = {
        "modelVersion": model.version,
        "modelHash": model.model_hash(),
        "documents": len(docs),
        "concepts": len(model.concepts),
        "relationships": len(model.relationships),
        "rules": len(model.rules),
        "warnings": len(report.warnings),
        "publications": {
            "neptune_statements": len(cypher),
            "palantir_objects": len(payload["objects"]),
            "palantir_links": len(payload["links"]),
        },
        "outputs": ["model.json", "graph.json", "neptune_load.cypher", "palantir_payload.json", "validation.json"],
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest
