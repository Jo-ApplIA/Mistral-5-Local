import sys
import types

import pytest

from app.inference import InferenceError, LocalModel


def test_missing_weights_raise_friendly_error(tmp_path):
    with pytest.raises(InferenceError, match="Poids introuvable"):
        LocalModel(tmp_path / "absent.gguf")


def test_missing_library_raises_friendly_error(tmp_path, monkeypatch):
    model_file = tmp_path / "modele.gguf"
    model_file.write_bytes(b"gguf")
    monkeypatch.setitem(sys.modules, "llama_cpp", None)
    with pytest.raises(InferenceError, match="llama-cpp-python manquant"):
        LocalModel(model_file)


def test_generate_returns_message_content(tmp_path, monkeypatch):
    model_file = tmp_path / "modele.gguf"
    model_file.write_bytes(b"gguf")

    class FakeLlama:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

        def create_chat_completion(self, messages, max_tokens, temperature):
            return {"choices": [{"message": {"content": "réponse locale"}}]}

        def close(self):
            pass

    fake_module = types.ModuleType("llama_cpp")
    fake_module.Llama = FakeLlama
    monkeypatch.setitem(sys.modules, "llama_cpp", fake_module)

    model = LocalModel(model_file, n_ctx=4096)
    messages = [{"role": "user", "content": "salut"}]
    assert model.generate(messages) == "réponse locale"
    assert model._llm.kwargs["n_ctx"] == 4096
    assert model._llm.kwargs["model_path"] == str(model_file)
    model.close()
