from __future__ import annotations

import tomllib
from pathlib import Path


PYPROJECT = Path(__file__).resolve().parents[1] / "pyproject.toml"


def test_pyproject_declares_release_package_metadata():
    config = tomllib.loads(PYPROJECT.read_text())

    assert config["build-system"]["build-backend"] == "setuptools.build_meta"

    project = config["project"]
    assert project["name"] == "trilobite"
    assert project["version"]
    assert project["requires-python"] == ">=3.14"
    dev_packages = {
        requirement.split(">=", maxsplit=1)[0]
        for requirement in project["optional-dependencies"]["dev"]
    }
    assert "pytest" in dev_packages
    assert "pytest-cov" in dev_packages

    package_finder = config["tool"]["setuptools"]["packages"]["find"]
    assert package_finder["where"] == ["src"]
    assert package_finder["include"] == ["trilobite*"]
