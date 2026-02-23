"""
NIS2 Compliance Test Suite - Shared fixtures and configuration.

Run with:
  cd analyzer
  pytest tests/nis2/ --project ../../Project1 -v

Or for a specific article:
  pytest tests/nis2/test_art21h_mfa.py --project ../../Project1 -v
"""
import json
import re
from pathlib import Path
import pytest


def pytest_addoption(parser):
    parser.addoption(
        "--project",
        action="store",
        required=True,
        help="Absolute or relative path to the Lovable project under test",
    )


@pytest.fixture(scope="session")
def project(request) -> Path:
    """Resolved path to the project root."""
    p = Path(request.config.getoption("--project")).resolve()
    assert p.exists(), f"Project path does not exist: {p}"
    return p


# ── Convenience helpers available to every test ──────────────────────────────

@pytest.fixture(scope="session")
def src(project) -> Path:
    return project / "src"


@pytest.fixture(scope="session")
def package_json(project) -> dict:
    path = project / "package.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text())


@pytest.fixture(scope="session")
def docker_compose(project) -> str:
    path = project / "docker-compose.yml"
    return path.read_text() if path.exists() else ""


@pytest.fixture(scope="session")
def static_config(project) -> dict:
    path = project / "staticwebapp.config.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text())


@pytest.fixture(scope="session")
def env_file(project) -> str:
    path = project / ".env"
    return path.read_text() if path.exists() else ""


@pytest.fixture(scope="session")
def kong_config(project) -> str:
    path = project / "volumes" / "api" / "kong.yml"
    return path.read_text() if path.exists() else ""


@pytest.fixture(scope="session")
def all_ts_files(src) -> list[Path]:
    return list(src.rglob("*.ts")) + list(src.rglob("*.tsx"))


@pytest.fixture(scope="session")
def all_src_content(all_ts_files) -> str:
    """Concatenated content of all source files - for broad pattern searches."""
    parts = []
    for f in all_ts_files:
        try:
            parts.append(f.read_text(encoding="utf-8"))
        except Exception:
            pass
    return "\n".join(parts)


def read(project: Path, relative: str) -> str:
    p = project / relative
    return p.read_text(encoding="utf-8") if p.exists() else ""
