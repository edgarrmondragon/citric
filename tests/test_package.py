# Copyright (c) 2026 Edgar Ramírez-Mondragón

"""Test package metadata."""

import pathlib
import tomllib
import typing
from importlib.metadata import version

import pytest
from packaging.specifiers import SpecifierSet
from packaging.version import Version

import citric
import citric.types
import citric.types.rest


def test_version() -> None:
    """Test that the version in __init__.py matches the version in pyproject.toml."""
    assert version("citric") == citric.__version__, (
        f"Version in __init__.py ({citric.__version__}) does not "
        f"match version in pyproject.toml ({version('citric')})"
    )


def test_python_classifiers() -> None:
    """Test that the Python classifiers and requires-python in pyproject.toml match."""
    with pathlib.Path("pyproject.toml").open("rb") as f:
        data = tomllib.load(f)

    versions = (
        Version(x.split(" :: ")[-1])
        for x in data["project"]["classifiers"]
        if x.startswith("Programming Language :: Python :: 3.")
    )
    requires_python = SpecifierSet(data["project"]["requires-python"])
    assert all(v in requires_python for v in versions)


@pytest.mark.parametrize("name", citric.types.rest.__all__)
def test_rest_types_resolvable(name: str) -> None:
    """Test that the annotations of the REST types can be resolved at runtime."""
    rest_type = getattr(citric.types.rest, name)
    for type_ in typing.get_args(rest_type) or (rest_type,):
        assert typing.get_type_hints(type_)


def test_rest_types_reexported() -> None:
    """Test that the REST types can still be imported from `citric.types`."""
    names = citric.types.rest.__all__
    assert set(names) <= set(citric.types.__all__)
    assert all(
        getattr(citric.types, name) is getattr(citric.types.rest, name)
        for name in names
    )
