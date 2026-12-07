"""Command-line entry point: ``eil build`` and ``eil query``."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .graph import load_graph
from .pipeline import PublicationMismatch, ValidationFailed, run_pipeline
from .query import GraphView

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ONTOLOGY = REPO_ROOT / "ontology" / "enterprise_model.json"


def _print_node(node) -> None:
    print(f"{node.id}\t{node.kind}\t{node.properties.get('label', node.properties.get('statement', ''))}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="eil", description="Enterprise Intelligence Layer PoC")
    sub = parser.add_subparsers(dest="command", required=True)

    build = sub.add_parser("build", help="ingest, extract, validate and publish")
    build.add_argument("--input", required=True, help="directory of .md / .txt sources")
    build.add_argument("--ontology", default=str(DEFAULT_ONTOLOGY))
    build.add_argument("--out", default="build", help="output directory")

    query = sub.add_parser("query", help="query a built graph.json")
    query.add_argument("--graph", required=True, help="path to graph.json")
    query.add_argument("--find", help="concepts whose label contains this text")
    query.add_argument("--neighbors", metavar="ID", help="neighbours of a node")
    query.add_argument("--predicate", help="restrict --neighbors to one predicate")
    query.add_argument("--path", nargs=2, metavar=("FROM", "TO"), help="shortest connection")
    query.add_argument("--rules", metavar="ID", help="rules that apply to a concept")
    query.add_argument("--provenance", metavar="ID", help="provenance of a node")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command == "build":
        try:
            manifest = run_pipeline(args.input, args.ontology, args.out)
        except (ValidationFailed, PublicationMismatch, ValueError, NotADirectoryError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        print(json.dumps(manifest, indent=2))
        return 0

    view = GraphView(load_graph(args.graph))
    try:
        if args.find is not None:
            for node in view.find_concepts(args.find):
                _print_node(node)
        if args.neighbors:
            for nb in view.neighbors(args.neighbors, args.predicate):
                arrow = "->" if nb.direction == "out" else "<-"
                print(f"{arrow}\t{nb.edge.predicate}\t{nb.node.id}")
        if args.path:
            found = view.path(*args.path)
            print(" -> ".join(found) if found else "no path")
        if args.rules:
            for rule in view.rules_for(args.rules):
                _print_node(rule)
        if args.provenance:
            print(json.dumps(view.provenance(args.provenance), indent=2))
    except KeyError as exc:
        print(f"error: {exc.args[0]}", file=sys.stderr)
        return 1
    return 0
