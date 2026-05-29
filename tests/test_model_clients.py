import pytest

from src.model_clients import MissingAPIKeyError


def test_missing_key_error_type_exists():
    assert issubclass(MissingAPIKeyError, RuntimeError)
