"""Configuration : chemins, constantes et résolution du token GitHub."""

from __future__ import annotations

import os
from pathlib import Path

APP_NAME = "Mistral-5-Local"
MAX_MODEL_BYTES = 250 * 1024**3
DEFAULT_MODEL_REPO = "ggml-org/NemoChonk-Nano-95B-A7B-Preview-GGUF"
DEFAULT_MODEL_FILE = "NemoChonk-Nano-95B-A7B-Preview-MXFP4.gguf"
GITHUB_TOKEN_ENV_VAR = "GITHUB_TOKEN"


def data_dir() -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", str(Path.home())))
        return base / APP_NAME
    return Path.home() / ".mistral-5-local"


def models_dir() -> Path:
    return data_dir() / "models"


def default_model_path() -> Path:
    return models_dir() / DEFAULT_MODEL_FILE


def resolve_github_token(env: dict | None = None) -> str | None:
    env = os.environ if env is None else env
    token = (env.get(GITHUB_TOKEN_ENV_VAR) or "").strip()
    return token or None
