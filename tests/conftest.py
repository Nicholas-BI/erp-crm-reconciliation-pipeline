import json
from pathlib import Path

import duckdb
import pytest

from generate import generate_data
from pipeline import run


@pytest.fixture(scope="session")
def built(tmp_path_factory):
    """Generate a fresh dataset and run the whole pipeline once for the test session."""
    root = tmp_path_factory.mktemp("build")
    generate_data.main(root / "data")
    code = run.main(["--raw", str(root / "data" / "raw"), "--db", str(root / "wh.duckdb"),
                     "--out", str(root / "output")])
    assert code == 0, "pipeline run failed"
    return root


@pytest.fixture(scope="session")
def con(built):
    c = duckdb.connect(str(built / "wh.duckdb"), read_only=True)
    yield c
    c.close()


@pytest.fixture(scope="session")
def planted(built):
    return json.loads((built / "data" / "planted_issues.json").read_text())
