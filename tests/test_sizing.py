import pytest

from app.config import MAX_MODEL_BYTES
from app.sizing import SizeLimitError, ensure_within_budget, format_bytes


def test_format_bytes_uses_binary_units():
    assert format_bytes(512) == "512.0 o"
    assert format_bytes(1024**2) == "1.0 Mo"
    assert format_bytes(MAX_MODEL_BYTES) == "250.0 Go"


def test_ensure_within_budget_accepts_exact_limit():
    assert ensure_within_budget(MAX_MODEL_BYTES) == MAX_MODEL_BYTES


def test_ensure_within_budget_rejects_over_limit():
    with pytest.raises(SizeLimitError):
        ensure_within_budget(MAX_MODEL_BYTES + 1)
