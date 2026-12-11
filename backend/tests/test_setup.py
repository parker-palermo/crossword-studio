"""Verify the development environment and package configuration."""

import sys
from importlib.metadata import version

import app


def test_python_version() -> None:
    assert sys.version_info >= (3, 12)


def test_package_import() -> None:
    assert app.__version__


def test_package_version() -> None:
    assert app.__version__ == version("crossword-studio")
