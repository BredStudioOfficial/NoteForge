import tomllib
from pathlib import Path

from noteforge import __version__


def test_initial_version():
    metadata = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
    assert metadata["project"]["version"] == "0.1.0a1"
    assert __version__ == "0.1.0-alpha.1"
