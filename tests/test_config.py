from app import config


def test_max_model_budget_is_250_gib():
    assert config.MAX_MODEL_BYTES == 250 * 1024**3


def test_resolve_github_token_from_env():
    assert config.resolve_github_token({"GITHUB_TOKEN": "  abc  "}) == "abc"


def test_resolve_github_token_missing_or_blank():
    assert config.resolve_github_token({}) is None
    assert config.resolve_github_token({"GITHUB_TOKEN": "   "}) is None


def test_default_model_path_uses_official_gguf_file():
    path = config.default_model_path()
    assert path.name == config.DEFAULT_MODEL_FILE
    assert path.parent.name == "models"
    assert config.DEFAULT_MODEL_REPO.startswith("ggml-org/")
