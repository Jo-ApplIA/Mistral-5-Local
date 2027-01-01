"""Garde-fous de taille : code + poids ne doivent pas dépasser 250 Go."""

from __future__ import annotations

from app.config import MAX_MODEL_BYTES

_UNITS = ("o", "Ko", "Mo", "Go", "To")


class SizeLimitError(ValueError):
    """Le poids demandé dépasse le budget autorisé."""


def format_bytes(size_bytes: float) -> str:
    size = float(size_bytes)
    for unit in _UNITS:
        if size < 1024 or unit == _UNITS[-1]:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} {_UNITS[-1]}"


def ensure_within_budget(size_bytes: int, max_bytes: int = MAX_MODEL_BYTES) -> int:
    if size_bytes > max_bytes:
        raise SizeLimitError(
            f"{format_bytes(size_bytes)} dépasse le budget de {format_bytes(max_bytes)}"
        )
    return size_bytes
