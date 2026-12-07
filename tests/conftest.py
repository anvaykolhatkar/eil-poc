from pathlib import Path

import pytest

from eil.build import build_model
from eil.ingest import ingest_directory
from eil.ontology import Ontology

REPO_ROOT = Path(__file__).resolve().parents[1]
SAMPLES = REPO_ROOT / "samples"
ONTOLOGY_PATH = REPO_ROOT / "ontology" / "enterprise_model.json"


@pytest.fixture
def samples_dir() -> Path:
    return SAMPLES


@pytest.fixture
def ontology_path() -> Path:
    return ONTOLOGY_PATH


@pytest.fixture
def ontology() -> Ontology:
    return Ontology.load(ONTOLOGY_PATH)


@pytest.fixture
def sample_model(ontology):
    return build_model(ingest_directory(SAMPLES), ontology)
