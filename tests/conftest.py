"""Shared fixtures for the test suite."""

import pytest

from slp_generator import SlpGenerator


@pytest.fixture(scope="session")
def gen() -> SlpGenerator:
    """A generator instance loaded with the bundled profile table.

    Loading the table is expensive; the instance keeps no state between
    ``get`` calls, so it is shared across the whole test session.
    """
    return SlpGenerator()
